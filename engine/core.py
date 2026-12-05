"""Core drawing kit: a small vector-ish canvas on top of Pillow.

Everything is authored in output-space pixels (1080x1920). The canvas draws at
SS x that size and downsamples at the end, which is where the anti-aliasing
comes from. A camera (zoom + pan) can be applied to every primitive so scenes
can push in without resampling the artwork.
"""
from __future__ import annotations

import math
import os
from contextlib import contextmanager

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SS = 2  # supersample factor
FONT_DIR = "/usr/share/fonts/truetype/dejavu"
FONT_BOLD = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")
FONT_REG = os.path.join(FONT_DIR, "DejaVuSans.ttf")

_FONTS: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}
_GLOWS: dict[tuple[str, int], Image.Image] = {}


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    key = (path, size)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(path, size)
    return _FONTS[key]


# ---------------------------------------------------------------- colours


def rgba(c: str | tuple, alpha: float = 1.0) -> tuple[int, int, int, int]:
    if isinstance(c, tuple):
        if len(c) == 4:
            return (c[0], c[1], c[2], int(c[3] * alpha))
        return (c[0], c[1], c[2], int(255 * alpha))
    c = c.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), int(255 * alpha))


def mix(a: str, b: str, t: float) -> str:
    t = clamp(t)
    ca, cb = rgba(a), rgba(b)
    return "#%02X%02X%02X" % tuple(int(ca[i] + (cb[i] - ca[i]) * t) for i in range(3))


# ---------------------------------------------------------------- maths


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else hi if x > hi else x


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smooth(t: float) -> float:
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t: float) -> float:
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in(t: float) -> float:
    t = clamp(t)
    return t ** 3


def ease_io(t: float) -> float:
    t = clamp(t)
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def remap(t: float, a: float, b: float, ease=smooth) -> float:
    """Progress of t through the window [a, b], eased."""
    if b <= a:
        return 1.0 if t >= b else 0.0
    return ease((t - a) / (b - a))


def pop(t: float, a: float, dur: float = 0.35) -> float:
    """0 -> 1 with a small overshoot, for things that land with a click."""
    p = clamp((t - a) / dur)
    if p <= 0:
        return 0.0
    k = 1.0
    q = p - 1
    return 1 + (k + 1) * q ** 3 + k * q ** 2


def arc_points(cx, cy, r, a0, a1, n=64):
    return [
        (cx + r * math.cos(math.radians(lerp(a0, a1, i / (n - 1)))),
         cy + r * math.sin(math.radians(lerp(a0, a1, i / (n - 1)))))
        for i in range(n)
    ]


def bezier(p0, p1, p2, p3, n=48):
    out = []
    for i in range(n):
        t = i / (n - 1)
        mt = 1 - t
        x = mt ** 3 * p0[0] + 3 * mt ** 2 * t * p1[0] + 3 * mt * t ** 2 * p2[0] + t ** 3 * p3[0]
        y = mt ** 3 * p0[1] + 3 * mt ** 2 * t * p1[1] + 3 * mt * t ** 2 * p2[1] + t ** 3 * p3[1]
        out.append((x, y))
    return out


def path_length(pts):
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def point_along(pts, u: float):
    u = clamp(u)
    total = path_length(pts)
    want = total * u
    run = 0.0
    for i in range(len(pts) - 1):
        seg = math.dist(pts[i], pts[i + 1])
        if run + seg >= want and seg > 0:
            f = (want - run) / seg
            return (lerp(pts[i][0], pts[i + 1][0], f), lerp(pts[i][1], pts[i + 1][1], f))
        run += seg
    return pts[-1]


# ---------------------------------------------------------------- canvas


class Canvas:
    def __init__(self, w: int, h: int, bg: str = "#0B1117"):
        self.w, self.h = w, h
        self.img = Image.new("RGB", (w * SS, h * SS), rgba(bg)[:3])
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.zoom = 1.0
        self.px, self.py = w / 2, h / 2
        self.ox = self.oy = 0.0
        self._stack = []

    # -- camera ----------------------------------------------------
    @contextmanager
    def camera(self, zoom: float = 1.0, focus=(None, None), pan=(0.0, 0.0)):
        self._stack.append((self.zoom, self.px, self.py, self.ox, self.oy))
        self.zoom = zoom
        self.px = self.w / 2 if focus[0] is None else focus[0]
        self.py = self.h / 2 if focus[1] is None else focus[1]
        self.ox, self.oy = pan
        try:
            yield self
        finally:
            self.zoom, self.px, self.py, self.ox, self.oy = self._stack.pop()

    # -- transform -------------------------------------------------
    def _pt(self, p):
        x, y = p
        return ((x - self.px) * self.zoom + self.px + self.ox) * SS, (
            (y - self.py) * self.zoom + self.py + self.oy) * SS

    def _pts(self, pts):
        return [self._pt(p) for p in pts]

    def _w(self, w):
        return max(1, int(round(w * self.zoom * SS)))

    def _s(self, s):
        return max(1, int(round(s * self.zoom * SS)))

    # -- primitives ------------------------------------------------
    def line(self, pts, width=2.0, color="#fff", alpha=1.0, dash=None,
             gap=None, cap=True):
        pts = list(pts)
        col = rgba(color, alpha)
        w = self._w(width)
        if dash:
            gap = gap if gap is not None else dash * 0.7
            pts = _dashify(pts, dash, gap)
        for seg in _segments(pts):
            self.d.line(self._pts(seg), fill=col, width=w, joint="curve" if cap else None)
        if cap and len(pts) == 1:
            self.circle(pts[0], width / 2, fill=color, alpha=alpha)

    def poly(self, pts, fill=None, outline=None, width=1.0, alpha=1.0):
        pts2 = self._pts(pts)
        if fill is not None:
            self.d.polygon(pts2, fill=rgba(fill, alpha))
        if outline is not None:
            self.d.line(pts2 + [pts2[0]], fill=rgba(outline, alpha),
                        width=self._w(width), joint="curve")

    def rrect(self, box, r=10, fill=None, outline=None, width=2.0, alpha=1.0):
        x0, y0, x1, y1 = box
        p0 = self._pt((x0, y0))
        p1 = self._pt((x1, y1))
        box2 = [p0[0], p0[1], p1[0], p1[1]]
        self.d.rounded_rectangle(
            box2, radius=self._s(r),
            fill=None if fill is None else rgba(fill, alpha),
            outline=None if outline is None else rgba(outline, alpha),
            width=self._w(width) if outline is not None else 0)

    def circle(self, c, r, fill=None, outline=None, width=2.0, alpha=1.0):
        c2 = self._pt(c)
        r2 = r * self.zoom * SS
        box = [c2[0] - r2, c2[1] - r2, c2[0] + r2, c2[1] + r2]
        self.d.ellipse(box,
                       fill=None if fill is None else rgba(fill, alpha),
                       outline=None if outline is None else rgba(outline, alpha),
                       width=self._w(width) if outline is not None else 0)

    def arc(self, c, r, a0, a1, width=2.0, color="#fff", alpha=1.0):
        pts = arc_points(c[0], c[1], r, a0, a1, 72)
        self.line(pts, width=width, color=color, alpha=alpha)

    def wedge(self, c, r, a0, a1, fill, alpha=1.0):
        pts = [self._pt(p) for p in arc_points(c[0], c[1], r, a0, a1, 64)]
        self.d.polygon(pts, fill=rgba(fill, alpha))

    # -- text ------------------------------------------------------
    def text(self, s, xy, size=40, color="#fff", alpha=1.0, anchor="ls",
             bold=True, tracking=0.0, stroke=0.0, stroke_color="#000",
             stroke_alpha=1.0, align="left"):
        f = font(FONT_BOLD if bold else FONT_REG, self._s(size))
        px, py = self._pt(xy)
        col = rgba(color, alpha)
        kw = {}
        if stroke:
            kw["stroke_width"] = self._s(stroke)
            kw["stroke_fill"] = rgba(stroke_color, stroke_alpha)
        if not tracking:
            self.d.text((px, py), s, font=f, fill=col, anchor=anchor, **kw)
            return
        # manual tracking for label type
        widths = [self.d.textlength(ch, font=f) for ch in s]
        total = sum(widths) + tracking * self.zoom * SS * (len(s) - 1)
        if anchor[0] == "m":
            x = px - total / 2
        elif anchor[0] == "r":
            x = px - total
        else:
            x = px
        for ch, wd in zip(s, widths):
            self.d.text((x, py), ch, font=f, fill=col, anchor="l" + anchor[1], **kw)
            x += wd + tracking * self.zoom * SS

    def text_width(self, s, size=40, bold=True, tracking=0.0):
        f = font(FONT_BOLD if bold else FONT_REG, self._s(size))
        w = sum(self.d.textlength(ch, font=f) for ch in s)
        return (w + tracking * self.zoom * SS * max(0, len(s) - 1)) / SS

    def wrap(self, s, size, max_w, bold=True, tracking=0.0):
        words = s.split()
        lines, cur = [], ""
        for word in words:
            trial = (cur + " " + word).strip()
            if self.text_width(trial, size, bold, tracking) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    # -- fills -----------------------------------------------------
    def glow(self, c, r, color="#F2B233", strength=0.55):
        if r <= 0 or strength <= 0:
            return
        key = (color, 128)
        if key not in _GLOWS:
            s = 128
            y, x = np.mgrid[0:s, 0:s]
            d = np.sqrt((x - s / 2) ** 2 + (y - s / 2) ** 2) / (s / 2)
            a = np.clip(1 - d, 0, 1) ** 2.2
            _GLOWS[key] = Image.fromarray((a * 255).astype(np.uint8), "L")
        sprite = _GLOWS[key]
        c2 = self._pt(c)
        r2 = int(r * self.zoom * SS)
        size = (r2 * 2, r2 * 2)
        if r2 < 2:
            return
        m = sprite.resize(size, Image.BILINEAR)
        if strength < 1:
            m = m.point(lambda v: int(v * strength))
        layer = Image.new("RGB", size, rgba(color)[:3])
        self.img.paste(layer, (int(c2[0] - r2), int(c2[1] - r2)), m)

    def hatch(self, box, spacing=10, angle=45, color="#5C7183", alpha=0.35,
              width=1.0, clip=None):
        """Diagonal hatching inside a rectangle (optionally clipped to a polygon)."""
        x0, y0, x1, y1 = box
        w, h = int((x1 - x0) * self.zoom * SS), int((y1 - y0) * self.zoom * SS)
        if w <= 1 or h <= 1:
            return
        tile = Image.new("L", (w, h), 0)
        td = ImageDraw.Draw(tile)
        step = max(2, int(spacing * self.zoom * SS))
        diag = int(math.hypot(w, h))
        for i in range(-diag, diag, step):
            if angle == 45:
                td.line([(i, 0), (i + h, h)], fill=230, width=max(1, int(width * self.zoom * SS)))
            else:
                td.line([(i, 0), (i - h, h)], fill=230, width=max(1, int(width * self.zoom * SS)))
        if clip is not None:
            mask = Image.new("L", (w, h), 0)
            md = ImageDraw.Draw(mask)
            pts = [((px - x0) * self.zoom * SS, (py - y0) * self.zoom * SS) for px, py in clip]
            md.polygon(pts, fill=255)
            tile = Image.fromarray(
                (np.asarray(tile).astype(np.uint16) * (np.asarray(mask) > 0)).astype(np.uint8), "L")
        if alpha < 1:
            tile = tile.point(lambda v: int(v * alpha))
        layer = Image.new("RGB", (w, h), rgba(color)[:3])
        pos = self._pt((x0, y0))
        self.img.paste(layer, (int(pos[0]), int(pos[1])), tile)

    def gradient_band(self, box, c0, c1, alpha=1.0, vertical=True, clip=None):
        x0, y0, x1, y1 = box
        x0b, y0b = self._pt((x0, y0))
        x1b, y1b = self._pt((x1, y1))
        w, h = max(1, int(x1b - x0b)), max(1, int(y1b - y0b))
        n = h if vertical else w
        t = np.linspace(0, 1, n)[:, None]
        a, b = np.array(rgba(c0)[:3]), np.array(rgba(c1)[:3])
        col = (a + (b - a) * t).astype(np.uint8)
        arr = np.repeat(col[:, None, :], w, axis=1) if vertical else \
            np.repeat(col[None, :, :], h, axis=0)
        layer = Image.fromarray(arr, "RGB")
        mask = Image.new("L", (w, h), int(255 * alpha))
        if clip is not None:
            md = ImageDraw.Draw(mask)
            md.polygon([((px - x0) * self.zoom * SS, (py - y0) * self.zoom * SS)
                        for px, py in clip], fill=int(255 * alpha))
        self.img.paste(layer, (int(x0b), int(y0b)), mask)

    def inset(self, cxy, r, fn, bg="#0E181F"):
        """Draw into a circular window; fn gets a canvas centred on (r, r)."""
        rr = int(r)
        sub = Canvas(rr * 2, rr * 2, bg)
        fn(sub, rr)
        mask = Image.new("L", (rr * 2 * SS,) * 2, 0)
        ImageDraw.Draw(mask).ellipse([0, 0, rr * 2 * SS - 1, rr * 2 * SS - 1], fill=255)
        p = self._pt((cxy[0] - rr, cxy[1] - rr))
        self.img.paste(sub.img, (int(p[0]), int(p[1])), mask)

    # -- composites ------------------------------------------------
    def down(self) -> Image.Image:
        return self.img.resize((self.w, self.h), Image.LANCZOS)


def _segments(pts):
    """Split a point list wherever there is a None (pen up)."""
    out, cur = [], []
    for p in pts:
        if p is None:
            if len(cur) > 1:
                out.append(cur)
            cur = []
        else:
            cur.append(p)
    if len(cur) > 1:
        out.append(cur)
    elif len(cur) == 1:
        out.append([cur[0], (cur[0][0] + 0.01, cur[0][1])])
    return out


def _dashify(pts, dash, gap):
    out, drawing, run = [], True, 0.0
    out.append(pts[0])
    for i in range(len(pts) - 1):
        p, q = pts[i], pts[i + 1]
        seg = math.dist(p, q)
        if seg == 0:
            continue
        pos = 0.0
        while pos < seg:
            limit = dash if drawing else gap
            step = min(limit - run, seg - pos)
            pos += step
            run += step
            f = pos / seg
            cur = (lerp(p[0], q[0], f), lerp(p[1], q[1], f))
            out.append(cur)
            if run >= limit - 1e-9:
                if drawing:
                    out.append(None)
                drawing = not drawing
                run = 0.0
                out.append(cur)
    return out


def rounded_path(pts, radius=28, steps=8):
    """Polyline with rounded corners (for cables, pipes, hoses)."""
    if len(pts) < 3:
        return list(pts)
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        p, q, r = pts[i - 1], pts[i], pts[i + 1]
        d1 = math.dist(p, q)
        d2 = math.dist(q, r)
        rad = min(radius, d1 * 0.45, d2 * 0.45)
        if rad < 1:
            out.append(q)
            continue
        a = (q[0] + (p[0] - q[0]) / d1 * rad, q[1] + (p[1] - q[1]) / d1 * rad)
        b = (q[0] + (r[0] - q[0]) / d2 * rad, q[1] + (r[1] - q[1]) / d2 * rad)
        out.append(a)
        for s in range(1, steps):
            t = s / steps
            mt = 1 - t
            out.append((mt ** 2 * a[0] + 2 * mt * t * q[0] + t ** 2 * b[0],
                        mt ** 2 * a[1] + 2 * mt * t * q[1] + t ** 2 * b[1]))
        out.append(b)
    out.append(pts[-1])
    return out
