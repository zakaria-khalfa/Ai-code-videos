"""The machines, drawn from code: wheels, bogies, locomotives, track, brakes."""
from __future__ import annotations

import math

from .core import (Canvas, arc_points, bezier, clamp, lerp, point_along, rgba,
                   smooth)
from .look import PAL


# --------------------------------------------------------------- track


def sleepers(c: Canvas, y, x0, x1, phase=0.0, spacing=56, alpha=1.0,
             color="#2A3A47"):
    n = int((x1 - x0) / spacing) + 3
    off = phase % spacing
    for i in range(n):
        x = x0 - spacing + i * spacing + off
        if x + spacing < x0 or x > x1:
            continue
        c.poly([(x, y), (x + 20, y), (x + 26, y + 13), (x + 6, y + 13)],
               fill=color, alpha=alpha)


def rail(c: Canvas, y, x0, x1, alpha=1.0, glow=0.0, accent="#F2B233"):
    # foot, web, head
    c.poly([(x0, y + 10), (x1, y + 10), (x1, y + 15), (x0, y + 15)],
           fill="#33424E", alpha=alpha)
    c.poly([(x0, y + 2), (x1, y + 2), (x1, y + 10), (x0, y + 10)],
           fill="#5D7182", alpha=alpha)
    c.poly([(x0, y), (x1, y), (x1, y + 3), (x0, y + 3)],
           fill="#93A7B6", alpha=alpha)
    if glow > 0:
        c.line([(x0, y + 1), (x1, y + 1)], width=3, color=accent, alpha=0.55 * glow)


# --------------------------------------------------------------- wheels


def wheel(c: Canvas, cx, cy, r, angle=0.0, alpha=1.0, accent="#F2B233",
          glow=0.0, spokes=6, rim="#7E93A3", hub="#46596A", dark="#1A242D"):
    """A wheel seen from the side, spokes rotating by `angle` radians."""
    if r <= 1 or alpha <= 0.01:
        return
    # tyre
    c.circle((cx, cy), r, fill=dark, alpha=alpha)
    c.circle((cx, cy), r, outline=rim, width=max(2.0, r * 0.075), alpha=alpha)
    c.circle((cx, cy), r * 0.86, outline=rgba(rim, 0.45), width=max(1.0, r * 0.03),
             alpha=alpha)
    # spokes
    for i in range(spokes):
        a = angle + i * 2 * math.pi / spokes
        c.line([(cx + math.cos(a) * r * 0.26, cy + math.sin(a) * r * 0.26),
                (cx + math.cos(a) * r * 0.8, cy + math.sin(a) * r * 0.8)],
               width=max(1.5, r * 0.075), color=rim, alpha=0.75 * alpha)
    # hub + bolts
    c.circle((cx, cy), r * 0.3, fill=hub, outline=rim, width=max(1.5, r * 0.05),
             alpha=alpha)
    c.circle((cx, cy), r * 0.1, fill="#93A7B6", alpha=alpha)
    for i in range(8):
        a = -angle * 0.8 + i * math.pi / 4
        c.circle((cx + math.cos(a) * r * 0.2, cy + math.sin(a) * r * 0.2),
                 max(1.2, r * 0.022), fill="#B9C7D2", alpha=alpha)
    if glow > 0:
        c.circle((cx, cy), r * 1.02, outline=accent, width=max(1.5, r * 0.04),
                 alpha=0.8 * glow)


def bogie(c: Canvas, cx, cy, r=100, alpha=1.0, motor=True, accent="#F2B233",
          glow=0.0, angle=0.0, spacing=None):
    """Side elevation of a two-axle bogie; cy is the wheel centreline."""
    if alpha <= 0.01:
        return
    sp = spacing if spacing else r * 1.58
    ax = [cx - sp, cx + sp]
    top = cy - r * 2.0
    # side frame, drawn behind the wheels
    c.poly([(ax[0] - r * 0.9, top), (ax[1] + r * 0.9, top),
            (ax[1] + r * 0.8, top + r * 0.62), (ax[0] - r * 0.8, top + r * 0.62)],
           fill="#2B3946", alpha=alpha)
    c.line([(ax[0] - r * 0.9, top + 2), (ax[1] + r * 0.9, top + 2)], width=3,
           color="#5C7183", alpha=0.9 * alpha)
    # the frame dips down over each axle box
    for x in ax:
        c.rrect((x - r * 0.42, top + r * 0.5, x + r * 0.42, cy - r * 0.18),
                r=r * 0.12, fill="#33424E", outline="#4A5E6D", width=1.6,
                alpha=alpha)
    # suspension springs above the axle boxes
    for x in ax:
        sx = x - r * 0.62
        pts = [(sx, top + r * 0.66)]
        for k in range(7):
            pts.append((sx + (k % 2) * 10 - 5, top + r * 0.66 + (k + 1) * 7))
        c.line(pts, width=2.6, color="#7E93A3", alpha=alpha)
    for i, x in enumerate(ax):
        wheel(c, x, cy, r, angle=angle + i * 0.7, alpha=alpha, glow=glow)
    c.line([(ax[0], cy), (ax[1], cy)], width=r * 0.14, color="#1A242D",
           alpha=0.95 * alpha)
    if motor:
        mx, my = cx, cy - r * 0.5
        c.rrect((mx - r * 0.5, my - r * 0.45, mx + r * 0.5, my + r * 0.45),
                r=r * 0.4, fill="#22303B", outline=accent, width=2.0, alpha=alpha)
        c.circle((mx, my), r * 0.3, outline="#4E6474", width=2, alpha=alpha)
        c.circle((mx, my), r * 0.1, fill=accent, alpha=alpha)


def wheelset_front(c: Canvas, cx, cy, gauge=300, r=120, alpha=1.0,
                   taper=0.0, flange=1.0, accent="#F2B233", angle=0.0):
    """Front elevation: two wheels on an axle, sitting on two railheads."""
    if alpha <= 0.01:
        return
    hw = gauge / 2
    for side in (-1, 1):
        x = cx + side * hw
        # wheel disc
        c.circle((x, cy), r, fill="#1A242D", alpha=alpha)
        c.circle((x, cy), r, outline="#7E93A3", width=r * 0.05, alpha=alpha)
        c.circle((x, cy), r * 0.2, fill="#46596A", outline="#7E93A3", width=2,
                 alpha=alpha)
        for i in range(6):
            a = angle + i * math.pi / 3
            c.line([(x + math.cos(a) * r * 0.22, cy + math.sin(a) * r * 0.22),
                    (x + math.cos(a) * r * 0.78, cy + math.sin(a) * r * 0.78)],
                   width=max(2, r * 0.05), color="#5C7183", alpha=0.7 * alpha)
        # flange: the inner lip, exaggerated by `flange`
        fx = x - side * r * 0.06
        c.line([(fx, cy - r), (fx + side * r * 0.16 * flange, cy - r + r * 0.05)],
               width=r * 0.1, color="#93A7B6", alpha=alpha)
        if taper > 0:
            # cone tread: the running surface is a slanted line, not flat
            outer = x + side * r * 0.98
            inner = x - side * r * 0.02
            c.poly([(outer, cy - r * (1 - taper)), (inner, cy - r),
                    (inner, cy - r + r * 0.06), (outer, cy - r * (1 - taper) + r * 0.06)],
                   fill=accent, alpha=0.55 * alpha)


def railhead_front(c: Canvas, cx, y, half=18, alpha=1.0, color="#5D7182"):
    c.poly([(cx - half, y), (cx + half, y), (cx + half * 0.62, y + 34),
            (cx - half * 0.62, y + 34)], fill=color, alpha=alpha)
    c.line([(cx - half, y), (cx + half, y)], width=2, color="#93A7B6", alpha=alpha)


# --------------------------------------------------------------- locomotive


def loco_side(c: Canvas, box, wheel_angle=0.0, alpha=1.0, accent="#F2B233",
              cutaway=None, glow=0.0, roof=True, livery=None, r=None):
    """Side elevation. box = (x0, y0, x1, y1) of the body shell (nose at x0).

    Returns the rail line (top of rail) so the caller can lay track under it.
    """
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    body = [
        (x0 + w * 0.055, y0 + h * 0.02), (x0 + w * 0.30, y0),
        (x1 - w * 0.02, y0), (x1, y0 + h * 0.10),
        (x1, y1 - h * 0.10), (x1 - w * 0.02, y1),
        (x0 + w * 0.12, y1), (x0 + w * 0.02, y1 - h * 0.22),
        (x0, y0 + h * 0.42),
    ]
    c.poly(body, fill=livery or "#25333F", alpha=alpha)
    if not livery:
        c.gradient_band((x0, y0, x1, y1), "#33445 2".replace(" ", ""), "#18222B",
                        alpha=0.85 * alpha, clip=body)
    c.poly(body, outline="#61798C" if not livery else "#8FA3B4", width=2.0,
           alpha=0.9 * alpha)
    # roof highlight
    c.line([(x0 + w * 0.07, y0 + h * 0.035), (x1 - w * 0.03, y0 + h * 0.02)],
           width=4, color="#93A7B6", alpha=0.65 * alpha)
    # cab windows at the nose end
    for i in range(2):
        wx = x0 + w * (0.075 + i * 0.072)
        c.rrect((wx, y0 + h * 0.16, wx + w * 0.055, y0 + h * 0.46), r=6,
                fill="#0E181F", outline="#8FA3B4", width=1.6, alpha=alpha)
        c.line([(wx + 4, y0 + h * 0.20), (wx + w * 0.04, y0 + h * 0.17)],
               width=3, color="#5C7183", alpha=0.5 * alpha)
    # louvres along the long hood
    for i in range(9):
        lx = x0 + w * (0.32 + i * 0.05)
        c.line([(lx, y0 + h * 0.24), (lx, y0 + h * 0.6)], width=3,
               color="#3C5261", alpha=0.8 * alpha)
    # a stripe
    c.line([(x0 + w * 0.03, y1 - h * 0.26), (x1 - w * 0.01, y1 - h * 0.26)],
           width=max(3, h * 0.05), color=accent, alpha=0.85 * alpha)
    # roof fans
    if roof:
        for i in range(2):
            fx = x1 - w * (0.085 + i * 0.07)
            c.rrect((fx - w * 0.03, y0 - h * 0.055, fx + w * 0.03, y0 + h * 0.035),
                    r=5, fill="#2E3E4B", outline="#5C7183", width=1.4, alpha=alpha)
    # fuel tank between the bogies
    rr = r if r else h * 0.30
    cy = y1 + h * 0.18 + rr
    c.rrect((x0 + w * 0.36, y1 - h * 0.02, x0 + w * 0.64, y1 + h * 0.14), r=6,
            fill="#1B2731", outline="#46596A", width=1.5, alpha=alpha)
    # bogies
    for bx in (x0 + w * 0.25, x1 - w * 0.22):
        bogie(c, bx, cy, r=rr, angle=wheel_angle, alpha=alpha, motor=False,
              glow=glow)
    # coupler at the nose
    c.rrect((x0 - w * 0.012, y1 - h * 0.18, x0 + w * 0.03, y1 - h * 0.08), r=3,
            fill="#46596A", alpha=alpha)
    if cutaway:
        cx0, cy0, cx1, cy1 = cutaway
        c.rrect((cx0, cy0, cx1, cy1), r=8, fill="#101A22", alpha=0.92 * alpha)
        c.rrect((cx0, cy0, cx1, cy1), r=8, outline=accent, width=2.0,
                alpha=0.75 * alpha)
    return cy + rr


def wagon_side(c: Canvas, box, alpha=1.0, r=None):
    """A freight wagon body on its own bogies; box = (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    c.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill="#1E2B36",
           alpha=alpha)
    for i in range(9):
        lx = x0 + w * (0.06 + i * 0.105)
        c.line([(lx, y0 + h * 0.14), (lx, y1 - h * 0.1)], width=2.5,
               color="#31434F", alpha=0.9 * alpha)
    c.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], outline="#4A5E6D",
           width=2.0, alpha=alpha)
    rr = r if r else h * 0.3
    cy = y1 + h * 0.18 + rr
    for bx in (x0 + w * 0.24, x1 - w * 0.24):
        bogie(c, bx, cy, r=rr, alpha=alpha, motor=False)


# --------------------------------------------------------------- misc


def cross(c: Canvas, cxy, size, color="#E2564A", alpha=1.0, width=8.0):
    x, y = cxy
    c.line([(x - size, y - size), (x + size, y + size)], width=width,
           color=color, alpha=alpha)
    c.line([(x - size, y + size), (x + size, y - size)], width=width,
           color=color, alpha=alpha)


def engine_block(c: Canvas, box, alpha=1.0, accent="#F2B233", phase=0.0,
                 pistons=4, fill="#22303B"):
    """A diesel engine block in side elevation, pistons moving with `phase`."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    c.rrect(box, r=h * 0.08, fill=fill, outline="#61798C", width=2.2, alpha=alpha)
    # cylinder head
    c.rrect((x0 + w * 0.02, y0 + h * 0.04, x1 - w * 0.02, y0 + h * 0.15), r=3,
            fill="#33424E", alpha=alpha)
    for i in range(pistons):
        px0 = x0 + w * (0.06 + i * (0.88 / pistons))
        pw = w * (0.78 / pistons)
        c.rrect((px0, y0 + h * 0.14, px0 + pw, y0 + h * 0.40), r=3,
                fill="#16212A", alpha=alpha)
        k = math.sin(phase + i * math.pi / 2)
        ph = h * (0.10 + 0.05 * k)
        c.rrect((px0 + pw * 0.18, y0 + h * 0.40 - ph * 0.2, px0 + pw * 0.82,
                 y0 + h * 0.40 + ph), r=2, fill=accent, alpha=0.9 * alpha)
        # conrod
        c.line([(px0 + pw * 0.5, y0 + h * 0.40 + ph),
                (px0 + pw * 0.5, y0 + h * 0.72)], width=max(2, w * 0.006),
               color="#93A7B6", alpha=0.8 * alpha)
    # crank line
    for i in range(pistons):
        px0 = x0 + w * (0.06 + i * (0.88 / pistons))
        c.circle((px0 + w * 0.36 / pistons, y0 + h * 0.72), h * 0.045,
                 fill="#46596A", outline="#7E93A3", width=1.5, alpha=alpha)
    c.line([(x0 + w * 0.05, y0 + h * 0.74), (x1 - w * 0.05, y0 + h * 0.74)],
           width=max(3, h * 0.02), color="#7E93A3", alpha=alpha)
    c.line([(x0 + w * 0.05, y0 + h * 0.80), (x1 - w * 0.05, y0 + h * 0.80)],
           width=2, color="#46596A", alpha=0.8 * alpha)


def generator(c: Canvas, cxy, r, spin=0.0, alpha=1.0, accent="#58D6E6",
              power=0.0):
    """A generator: a stator ring of copper coils around a spinning rotor."""
    cx, cy = cxy
    c.circle(cxy, r, fill="#16212A", outline="#61798C", width=r * 0.05, alpha=alpha)
    # stator coils
    for i in range(12):
        a = i * math.pi / 6
        c.circle((cx + math.cos(a) * r * 0.84, cy + math.sin(a) * r * 0.84),
                 r * 0.13, fill="#3C5261", alpha=0.9 * alpha)
        c.circle((cx + math.cos(a) * r * 0.84, cy + math.sin(a) * r * 0.84),
                 r * 0.075, fill=accent, alpha=(0.25 + 0.65 * power) * alpha)
    # air gap + rotor
    c.circle(cxy, r * 0.66, fill="#101A22", outline="#4A5E6D", width=r * 0.02,
             alpha=alpha)
    for i in range(4):
        a = spin + i * math.pi / 2
        c.line([(cx + math.cos(a) * r * 0.16, cy + math.sin(a) * r * 0.16),
                (cx + math.cos(a) * r * 0.58, cy + math.sin(a) * r * 0.58)],
               width=max(4, r * 0.1), color=accent, alpha=alpha)
    c.circle(cxy, r * 0.19, fill="#22303B", outline=accent, width=r * 0.03,
             alpha=alpha)
    c.circle(cxy, r * 0.07, fill=accent, alpha=alpha)
    if power > 0:
        for k in range(3):
            ph = (spin * 0.25 + k / 3) % 1.0
            c.circle(cxy, r * (1.0 + 0.5 * ph), outline=accent, width=2.5,
                     alpha=(1 - ph) * 0.35 * power * alpha)


def current(c: Canvas, path, t, alpha=1.0, accent="#58D6E6", speed=0.55,
            count=7, size=5.0, width=3.0):
    """Dashes of current running along a polyline, plus a faint rail beneath."""
    if alpha <= 0.01:
        return
    c.line(path, width=width * 0.8, color=accent, alpha=0.22 * alpha)
    for i in range(count):
        u = (t * speed + i / count) % 1.0
        p = point_along(path, u)
        q = point_along(path, min(1.0, u + 0.02))
        c.line([p, q], width=width, color=accent, alpha=alpha)
        c.circle(p, size * 0.55, fill=accent, alpha=0.8 * alpha)


def spring(c: Canvas, x, y0, y1, turns=8, amp=13, color="#8296A7", width=3.0,
           alpha=1.0):
    pts = []
    n = turns * 8
    for i in range(n):
        f = i / (n - 1)
        pts.append((x + (amp if i % 2 else -amp), lerp(y0, y1, f)))
    c.line(pts, width=width, color=color, alpha=alpha)


def gauge(c: Canvas, cxy, r, value, alpha=1.0, accent="#F2B233", label=None):
    """Dial gauge; value 0..1 drives the needle from 200deg to -20deg."""
    cx, cy = cxy
    c.circle(cxy, r, fill="#101A22", outline="#61798C", width=r * 0.08, alpha=alpha)
    for i in range(11):
        a = math.radians(200 - i * 22)
        c.line([(cx + math.cos(a) * r * 0.8, cy + math.sin(a) * r * 0.8),
                (cx + math.cos(a) * r * 0.66, cy + math.sin(a) * r * 0.66)],
               width=2, color="#61798C", alpha=alpha)
    a = math.radians(200 - clamp(value) * 220)
    c.line([(cx, cy), (cx + math.cos(a) * r * 0.62, cy + math.sin(a) * r * 0.62)],
           width=max(2.5, r * 0.07), color=accent, alpha=alpha)
    c.circle(cxy, r * 0.1, fill="#93A7B6", alpha=alpha)
    if label:
        c.text(label, (cx, cy + r * 1.55), size=r * 0.4, color="#8296A7",
               alpha=alpha, anchor="ms", bold=True, tracking=2)


def brake_shoe(c: Canvas, cxy, angle, r, thickness=16, alpha=1.0, color="#8E5A52",
               apply_=0.0):
    cx, cy = cxy
    c.arc(cxy, r + thickness * 1.6 - apply_ * 8, angle - 24, angle + 24,
          width=thickness, color=color, alpha=alpha)
