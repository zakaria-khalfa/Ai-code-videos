"""Staging: cameras, the painted ground plane, and labels that stick to 3D parts."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from . import models, raster
from .core import Canvas, clamp, ease_io, lerp, mix
from .glb import Scene, box, cylinder
from .look import PAL, tag

WORLDS: dict[str, Scene] = {}

# the caption band's top edge (see style.caption.y in the episode spec): no
# pinned label may sit inside it, or the label and the subtitle collide.
CAP_BAND = 1250


def hex_rgb(s: str):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def train_world(wagons=1, track_len=110, lod=1, speed=9.0) -> Scene:
    """A locomotive on a stretch of track, ready to run."""
    key = f"train{wagons}-{track_len}-{lod}"
    if key not in WORLDS:
        sc = Scene(key)
        models.train(sc, wagons=wagons, lod=lod)
        models.track(sc, length=track_len)
        models.set_speed(sc, 1.0)     # rate scaled per frame by drive()
        WORLDS[key] = sc
    return WORLDS[key]


def wheelset_world() -> Scene:
    """A single wheelset on a length of rail, for the coned-tread shot."""
    key = "wheelset"
    if key not in WORLDS:
        sc = Scene(key)
        models.track(sc, length=70)
        sc.add("ws", *box(0.001, 0.001, 0.001), color=(0.2, 0.2, 0.2))
        models.wheel(sc, "ws_wl", "ws", 0.0, -models.GAUGE / 2, seg=16, spokes=6)
        models.wheel(sc, "ws_wr", "ws", 0.0, models.GAUGE / 2, seg=16, spokes=6)
        sc.add("ws_axle", *cylinder(0.09, 1.62, seg=8, axis="z"), parent="ws",
               t=(0, 0.625, 0), color=models.C["frame"], metal=0.4)
        WORLDS[key] = sc
    return WORLDS[key]


def brake_world() -> Scene:
    return train_world(wagons=0, track_len=190)


def drive(sc: Scene, st: float, speed=9.0, spacing=0.75):
    """Roll the wheels and stream the sleepers past a still camera."""
    for p in sc.parts:
        if p.anim and p.anim.get("axis") == "z":
            p.anim["rate"] = speed / models.WHEEL_R
        elif p.anim and p.anim.get("axis") == "x" and p.name in (
                "engine_gen", "engine_shaft"):
            p.anim["rate"] = speed / models.WHEEL_R * 1.6
    for p in sc.parts:
        if p.name == "track_sleepers":
            p.t = ((st * speed) % spacing, p.t[1], p.t[2])


def open_up(sc: Scene):
    """Hide the body, keep the running gear: the film's cutaway grammar."""
    keep = ("_wl", "_wr", "_disc", "_hub", "_spoke", "_axle", "_abox",
            "track_", "bogie", "_shoe", "_brakehead")
    return {p.name for p in sc.parts
            if not any(t in p.name for t in keep)}


def names(sc: Scene, *prefixes):
    out = set()
    for p in sc.parts:
        if any(p.name.startswith(x) for x in prefixes):
            out.add(p.name)
    return out


def dither(sc: Scene, on, *prefixes, amount=0.5):
    pref = prefixes or ("",)
    for p in sc.parts:
        if any(p.name.startswith(x) for x in pref):
            p.dither = amount if on else 0.0


# ---------------------------------------------------------------- ground

def horizon_y(cam: raster.Camera, c: Canvas):
    """Where the flat ground meets the sky, in canvas pixels."""
    fwd = cam.target - cam.eye
    fwd[1] = 0.0
    n = np.linalg.norm(fwd)
    if n < 1e-6:
        return None
    p = cam.eye + fwd / n * 1.0e6
    p[1] = 0.0
    return raster.project(cam, p, c)


def paint_ground(c: Canvas, cam: raster.Camera, near="#0A1016", far="#1A2530",
                 haze=None, haze_strength=0.0, fade=0.0):
    """A flat plane, painted in 2D: the horizon is a line and the rest is a ramp.

    (A 900 m quad would cost more pixels than the whole train.)
    """
    hy = horizon_y(cam, c)
    h = c.h
    hy = float(h * 0.5) if hy is None else float(hy[1])
    top = int(max(-400, min(h, hy)))
    ramp = Image.new("RGBA", (1, h), (0, 0, 0, 0))
    px = ramp.load()
    n0, f0 = np.array(hex_rgb(near), float), np.array(hex_rgb(far), float)
    hz = np.array(hex_rgb(haze), float) if haze else f0
    for y in range(h):
        if y < top:
            continue
        u = clamp((y - top) / max(1.0, h - top))
        k = u ** 0.62
        col = f0 + (n0 - f0) * k
        if haze_strength:
            g = max(0.0, 1.0 - abs(y - top) / (h * 0.16)) ** 2.0
            col = col + (hz - col) * (g * haze_strength)
        a = 255 if y > top + 26 else int(255 * (y - top) / 26 * (1 - fade))
        px[0, y] = (int(col[0]), int(col[1]), int(col[2]), max(0, a))
    ramp = ramp.resize((c.w, h), Image.BILINEAR)
    c.img.paste(ramp, (0, 0), ramp)


def _shadow(c: Canvas, cam: raster.Camera, x0, x1, half_w=1.75, alpha=0.45,
           colour=(3, 6, 9), y=0.03):
    """A soft footprint under the machine so it sits on the ground."""
    cx = (x0 + x1) / 2
    for k, a in ((1.0, 0.26), (0.78, 0.26), (0.55, 0.24), (0.34, 0.20)):
        hw = half_w * k
        pts = []
        for xx, zz in ((x0, -hw), (x1, -hw), (x1, hw), (x0, hw)):
            p = raster.project(cam, (cx + (xx - cx) * k, y, zz), c)
            if p is None:
                break
            pts.append(p)
        if len(pts) == 4:
            c.poly(pts, fill=colour, alpha=a * alpha)


# ---------------------------------------------------------------- camera

def cam(eye, target, fov=34.0) -> raster.Camera:
    return raster.Camera(eye=eye, target=target, fov=fov)


def dolly(a: raster.Camera, b: raster.Camera, u: float, settle: float = 0.86) -> raster.Camera:
    """Travel from a to b over the first `settle` of the shot, then hold.

    The camera arrives before the shot does (onetake: a camera that chases must
    also *stop*, or every shot ends in an asymptote and the cut is the only
    thing that ever rests). The hold is what lets a pinned label be read.
    """
    u = ease_io(clamp(clamp(u) / max(1e-6, settle)))
    return raster.Camera(a.eye + (b.eye - a.eye) * u,
                         a.target + (b.target - a.target) * u,
                         fov=lerp(a.fov, b.fov, u))


def frame(c: Canvas, sc: Scene, cam: raster.Camera, st: float, speed=9.0,
          fog=(30, 130), hide=None, ground=True, near="#0A1016",
          far="#18222C", haze=None, haze_strength=0.0, alpha=1.0, lift=0.0,
          lights=None, shadow=None):
    """Ground, then the 3D pass, then nothing else — overlays go on top."""
    drive(sc, st, speed)
    if ground:
        paint_ground(c, cam, near=near, far=far, haze=haze,
                     haze_strength=haze_strength)
    if shadow:
        _shadow(c, cam, *shadow)
    layer = raster.render_layer(c, sc, cam, st, fog=fog, hide=hide, alpha=alpha,
                                lift=lift, lights=lights)
    raster.paste(c, layer)


# ---------------------------------------------------------------- labels

def pin(c: Canvas, cam: raster.Camera, point, text, dx=-190, dy=-84,
        color="#EDF1F5", accent="#F2B233", alpha=1.0, size=32, progress=1.0,
        dot=5.5):
    """A dot on a 3D point, a dashed leader, and a label at the end of it."""
    if alpha <= 0.01:
        return None
    p = raster.project(cam, point, c)
    if p is None:
        return None
    q = (p[0] + dx, p[1] + dy)
    # keep the label inside the frame and out of the caption band
    tw = c.text_width(text, size, True, 2.2)
    x0, x1 = (q[0], q[0] + tw) if dx >= 0 else (q[0] - tw, q[0])
    shift = 0.0
    if x1 > c.w - 44:
        shift = (c.w - 44) - x1
    if x0 + shift < 44:
        shift = 44 - x0
    q = (q[0] + shift, min(q[1], CAP_BAND - 8))
    k = clamp(progress)
    end = (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)
    c.line([p, end], width=2.2, color=accent, alpha=0.85 * alpha, dash=8, gap=6)
    c.circle(p, dot, fill=accent, alpha=alpha)
    if k > 0.85:
        tag(c, text, (q[0], q[1] - 6 if dx < 0 else q[1] - 6), color=color,
            alpha=alpha * clamp((k - 0.85) / 0.15), size=size,
            align="left" if dx >= 0 else "right",
            stroke=max(2.0, size * 0.11))     # labels ride over busy steel
    return p
