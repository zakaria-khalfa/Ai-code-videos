"""Shared look: background plate, grain, captions, labels, callouts."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .core import (SS, Canvas, clamp, font, rgba, smooth, ease_out, mix, FONT_BOLD,
                   FONT_REG, lerp, pop)

PAL = {
    "bg": "#0B1117",
    "ink": "#EDF1F5",
    "dim": "#8296A7",
    "steel": "#5C7183",
    "accent": "#F2B233",
    "accent2": "#58D6E6",
    "warn": "#E2564A",
}


# --------------------------------------------------------------- background


def background(w: int, h: int, pal=PAL, grid=True, horizon=None, warm=None):
    """A pre-rendered plate: vertical gradient, faint blueprint grid, vignette."""
    W, H = w * SS, h * SS
    top = np.array(rgba(mix(pal["bg"], "#16232E", 0.25))[:3], dtype=np.float32)
    mid = np.array(rgba(mix(pal["bg"], "#1B2A36", 0.45))[:3], dtype=np.float32)
    bot = np.array(rgba(mix(pal["bg"], "#05080B", 0.6))[:3], dtype=np.float32)

    ys = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    hy = 0.62 if horizon is None else horizon
    t1 = np.clip(ys / max(1e-3, hy), 0, 1)
    t2 = np.clip((ys - hy) / max(1e-3, 1 - hy), 0, 1)
    col = top[None, :] * (1 - t1) + mid[None, :] * t1
    col = col * (1 - t2) + bot[None, :] * t2
    arr = np.repeat(col[:, None, :], W, axis=1).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")

    if grid:
        d = ImageDraw.Draw(img, "RGBA")
        step = 48 * SS
        xs = range(0, W + step, step)
        ys_ = range(0, H + step, step)
        for i, x in enumerate(xs):
            a = 16 if (x // step) % 5 else 30
            d.line([(x, 0), (x, H)], fill=(120, 168, 200, a), width=SS)
        for y in ys_:
            a = 16 if (y // step) % 5 else 30
            d.line([(0, y), (W, y)], fill=(120, 168, 200, a), width=SS)

    # vignette + optional warm pool of light
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx / W - 0.5) * 2
    ny = (yy / H - 0.5) * 2
    vig = np.clip(1.0 - 0.42 * (nx ** 2 * 0.75 + ny ** 2 * 0.85), 0.3, 1.0)
    if warm is not None:
        cx, cy, rad, amt = warm
        dx = (xx - cx * W) / (rad * W)
        dy = (yy - cy * H) / (rad * W)
        pool = np.exp(-(dx ** 2 + dy ** 2) * 2.2) * amt
        a = np.asarray(img, dtype=np.float32)
        warm_col = np.array(rgba(pal["accent"])[:3], dtype=np.float32)
        a = a + (warm_col[None, None, :] - a) * pool[:, :, None]
        arr = np.clip(a * vig[:, :, None], 0, 255).astype(np.uint8)
    else:
        arr = np.clip(np.asarray(img, dtype=np.float32) * vig[:, :, None],
                      0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


# --------------------------------------------------------------- grade

_LUT = None


def _luts():
    """The grading LUTs: filmic S-curve, cool shadows, warm highlights.

    This is the fourth layer of the stack (mesh -> assets -> type -> **grade**
    -> grain+vignette): the picture is drawn, then the whole composite goes
    through one curve so the 3D render, the type and the callouts sit in the
    same light instead of looking pasted on.
    """
    global _LUT
    if _LUT is not None:
        return _LUT
    x = np.linspace(0.0, 1.0, 256, dtype=np.float32)
    y = 0.5 + (x - 0.5) * 1.14                       # contrast about mid grey
    y = np.clip(y, 0.0, 1.0)
    y = y - 0.16 * np.maximum(0.0, y - 0.80) ** 1.25  # shoulder: highlights roll, never clip
    y = y + 0.028 * (1.0 - y) ** 3                    # toe lift: black is #070A0D, not #000
    y = np.clip(y, 0.0, 1.0)
    r = y + 0.026 * y ** 2 - 0.014 * (1 - y) ** 2     # warm highs, cool shadows
    b = y + 0.022 * (1 - y) ** 2 - 0.016 * y ** 2
    g = 0.5 * (r + b) + 0.004 * y
    _LUT = [np.clip(np.round(c * 255.0), 0, 255).astype(np.uint8)
            for c in (r, g, b)]
    return _LUT


def grade(img: Image.Image) -> Image.Image:
    """One LUT pass over the finished composite (lookup table, ~12 ms)."""
    lut = _luts()
    a = np.asarray(img)
    out = np.empty_like(a)
    for i in range(3):
        out[..., i] = lut[i][a[..., i]]
    return Image.fromarray(out, "RGB")


# --------------------------------------------------------------- grain

_GRAIN = []


def grain_frames(h: int, w: int, n: int = 2, amount: float = 2.6):
    global _GRAIN
    if _GRAIN:
        return _GRAIN
    rng = np.random.default_rng(7)
    for _ in range(n):
        g = rng.normal(0, amount, (h, w, 1)).astype(np.int16)
        _GRAIN.append(g)
    return _GRAIN


def apply_grain(img: Image.Image, i: int = 0) -> Image.Image:
    """A fixed grain plate: texture without the cost of per-frame noise.

    Per-frame random noise is the worst case for a video codec (it cost 60
    Mbit/s here); the same pattern every frame still reads as film grain and
    the encoder can predict it.
    """
    frames = grain_frames(img.height, img.width)
    arr = np.asarray(img, dtype=np.int16) + frames[0]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


# --------------------------------------------------------------- type


def kicker(c: Canvas, text: str, xy=(64, 104), color="#8FA3B4", alpha=1.0, size=26):
    """Small tracked label with a rule under it, top-left of the frame."""
    c.text(text.upper(), xy, size=size, color=color, alpha=alpha, bold=True,
           tracking=3.4, anchor="ls")
    w = c.text_width(text.upper(), size, True, 3.4)
    c.line([(xy[0], xy[1] + 16), (xy[0] + w, xy[1] + 16)], width=2,
           color=color, alpha=0.45 * alpha)


def tag(c: Canvas, text: str, xy, color="#EDF1F5", alpha=1.0, size=26,
        align="left", bg=None, tracking=2.2, stroke=0.0):
    """A small label; align 'left' puts xy at the left baseline edge."""
    if alpha <= 0.01:
        return
    w = c.text_width(text, size, True, tracking)
    x, y = xy
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    if bg is not None:
        pad = 9
        c.rrect((x - pad, y - size - 6, x + w + pad, y + 8), r=6,
                fill=bg, alpha=0.72 * alpha)
    c.text(text, (x, y), size=size, color=color, alpha=alpha, bold=True,
           tracking=tracking, anchor="ls",
           stroke=stroke, stroke_color="#05080B", stroke_alpha=0.85 * alpha)


def action_line(c: Canvas, pts, color="#F2B233", alpha=1.0, width=3.0, dash=9):
    """Thin leader line with a dot at each end, used to tie a label to a part."""
    if alpha <= 0.01:
        return
    c.line(pts, width=width, color=color, alpha=alpha, dash=dash, gap=7)
    c.circle(pts[-1], 5.5, fill=color, alpha=alpha)


def arrow(c: Canvas, p0, p1, color="#F2B233", width=4.0, alpha=1.0, head=16,
          curve=None, dash=None, progress=1.0):
    """Straight or quadratic-curved arrow; `progress` draws it on."""
    if progress <= 0.001 or alpha <= 0.001:
        return
    if curve is not None:
        pts = []
        n = 40
        for i in range(n):
            t = i / (n - 1)
            mt = 1 - t
            x = mt ** 2 * p0[0] + 2 * mt * t * curve[0] + t ** 2 * p1[0]
            y = mt ** 2 * p0[1] + 2 * mt * t * curve[1] + t ** 2 * p1[1]
            pts.append((x, y))
    else:
        pts = [p0, p1]
    total = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    keep = total * clamp(progress)
    out, run = [pts[0]], 0.0
    for i in range(len(pts) - 1):
        seg = math.dist(pts[i], pts[i + 1])
        if run + seg >= keep:
            f = (keep - run) / seg if seg else 0
            out.append((lerp(pts[i][0], pts[i + 1][0], f), lerp(pts[i][1], pts[i + 1][1], f)))
            break
        out.append(pts[i + 1])
        run += seg
    if len(out) < 2:
        return
    c.line(out, width=width, color=color, alpha=alpha, dash=dash, gap=7)
    tip = out[-1]
    prev = out[-2] if len(out) > 1 else p0
    ang = math.atan2(tip[1] - prev[1], tip[0] - prev[0])
    for s in (+1, -1):
        c.line([tip, (tip[0] - head * math.cos(ang + s * 0.42),
                      tip[1] - head * math.sin(ang + s * 0.42))],
               width=width, color=color, alpha=alpha)


# --------------------------------------------------------------- captions


def draw_captions(c: Canvas, words, size=62, y=1400, max_w=880, alpha=1.0,
                  highlight="#F2B233", dim="#EDF1F5", active=True):
    """words: list of (text, is_active). Draws centred, wrapped, with outline."""
    if not words or alpha <= 0.01:
        return
    lines = []
    cur, cur_w = [], 0.0
    space = c.text_width(" ", size)
    for w, act in words:
        ww = c.text_width(w, size)
        if cur and cur_w + space + ww > max_w:
            lines.append(cur)
            cur, cur_w = [], 0.0
        cur.append((w, ww, act))
        cur_w += (space if len(cur) > 1 else 0) + ww
    if cur:
        lines.append(cur)
    # never leave one word stranded on its own line
    if len(lines) > 1 and len(lines[-1]) == 1 and len(lines[-2]) > 2:
        lines[-1].insert(0, lines[-2].pop())

    lh = size * 1.24
    top = y - (len(lines) - 1) * lh / 2
    for li, line in enumerate(lines):
        width = sum(w for _, w, _ in line) + space * (len(line) - 1)
        x = c.w / 2 - width / 2
        yy = top + li * lh
        for w, ww, act in line:
            col = highlight if (act and active) else dim
            c.text(w, (x, yy), size=size, color=col, alpha=alpha, bold=True,
                   anchor="ls", stroke=size * 0.17, stroke_color="#05080B",
                   stroke_alpha=0.9 * alpha)
            x += ww + space


def draw_endcard(c: Canvas, text, sub=None, y=1470, alpha=1.0):
    if alpha <= 0.01:
        return
    c.text(text.upper(), (c.w / 2, y), size=30, color="#EDF1F5", alpha=alpha,
           bold=True, tracking=5.0, anchor="ms")
    if sub:
        c.text(sub, (c.w / 2, y + 46), size=22, color="#8296A7", alpha=alpha,
               anchor="ms", tracking=1.5, bold=False)
