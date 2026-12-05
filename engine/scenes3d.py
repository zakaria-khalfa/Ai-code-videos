"""The seven shots, staged in 3D and finished with the film's 2D type layer."""
from __future__ import annotations

import math

from . import models, stage
from .core import Canvas, clamp, ease_io, ease_out, lerp, smooth
from .look import PAL, draw_captions, tag

W, H = 1080, 1920
AMBER = "#F2B233"
CYAN = "#58D6E6"
KEEP_WHEELS = ("_w", "_tyre", "_disc", "_hub", "_spoke", "_axle", "_abox",
               "track_", "bogie")


def _fade(st, t_in=0.0, dur=0.35, t_out=None):
    a = smooth((st - t_in) / dur) if dur > 0 else 1.0
    if t_out is not None:
        a *= 1 - smooth((st - t_out) / 0.3)
    return clamp(a)


def hookcard(c: Canvas, text, y, alpha=1.0, size=74, color=None, tracking=1.5,
             fit=930):
    """The card that wins the scroll: one line, big, outlined, upper third.

    Entrance is three properties at once (rise, scale, alpha) over nine frames,
    and the line is fitted to `fit` px so the longest hook never touches the
    frame edge — at 78 px "A HUNDRED WAGONS." measured 1004 px on a 1080 frame.
    """
    if alpha <= 0.01:
        return
    t = text.upper()
    w = c.text_width(t, size, True, tracking)
    if w > fit:
        size = size * fit / w
    e = alpha                                    # entrance rides on the fade
    y = y + 30.0 * (1.0 - e)
    size = size * (0.94 + 0.06 * e)
    c.text(t, (c.w / 2, y), size=size, color=color or PAL["ink"],
           alpha=alpha, bold=True, anchor="ms", tracking=tracking,
           stroke=size * 0.15, stroke_color="#05080B",
           stroke_alpha=0.92 * alpha)


def rule(c: Canvas, y, w=110, alpha=1.0, color=AMBER):
    if alpha <= 0.01:
        return
    c.line([(c.w / 2 - w / 2, y), (c.w / 2 + w / 2, y)], width=3.5, color=color,
           alpha=alpha)


# ---------------------------------------------------------------- shot 1

def s01_hook(c: Canvas, k):
    """Hook: the whole train, moving, with the promise typed on frame one."""
    sc = stage.train_world(wagons=2, track_len=190)
    st, dur = k.st, k.dur
    t_100 = k.word("v01", "hundred")
    t_never = k.word("v01", "never")
    t_wheel = k.word("v01", "wheel")

    a = stage.cam((-34.0, 5.4, 11.0), (1.2, 4.55, 0.3), fov=40)
    b = stage.cam((-30.6, 4.75, 10.0), (0.5, 4.35, 0.3), fov=38.5)
    cam = stage.dolly(a, b, st / max(0.1, dur * 0.85))
    tight = st > t_never + 0.04   # hard cut onto the wheels on the beat
    if tight:
        u = clamp((st - t_wheel) / max(0.6, dur - t_wheel))
        cam = stage.dolly(stage.cam((-16.5, 2.35, 7.4), (-5.6, 0.98, 0.62),
                                    fov=33),
                          stage.cam((-13.8, 2.15, 6.3), (-5.45, 0.95, 0.62),
                                    fov=34), u)

    stage.frame(c, sc, cam, st, speed=9.5 if not tight else 5.0, fog=(34, 150),
                hide=stage.open_up(sc) if tight else None,
                shadow=None if tight else (-10.4, 9.6))

    big = 86
    if getattr(k, "poster", False):
        return                # the cover sets its own three words over this frame
    if st < t_100:
        al = _fade(st, -0.20, 0.24, t_100 - 0.08)   # already at 0.93 on frame 1
        hookcard(c, "ONE ENGINE.", 468, al, big)
        rule(c, 512, 120, 0.85 * al)
    elif st < t_never:
        al = _fade(st, t_100 - 0.34, 0.24, t_never - 0.08)
        hookcard(c, "A HUNDRED WAGONS.", 468, al, big - 6)
        rule(c, 512, 120, 0.85 * al)
    else:
        al = _fade(st, t_never - 0.36, 0.26)
        hookcard(c, "NEVER TOUCHES", 432, al, big)
        hookcard(c, "A WHEEL", 528, al, big, color=AMBER)
        rule(c, 572, 120, 0.85 * al)

    a_dot = _fade(st, t_wheel + 0.08, 0.35)
    if a_dot > 0:
        p = stage.pin(c, cam, (-4.9, 0.58, 0.74), "STEEL WHEELS", dx=-10,
                      dy=150, alpha=a_dot, size=32,
                      progress=clamp((st - t_wheel) / 0.4))
        if p:
            c.circle(p, 17, outline=AMBER, width=2.0, alpha=0.45 * a_dot)


# ---------------------------------------------------------------- shot 2

def s02_generator(c: Canvas, k):
    """The hood goes see-through: engine, shaft, generator."""
    sc = stage.train_world(wagons=0, track_len=190)
    st, dur = k.st, k.dur
    shell = ("loco_hood", "loco_roofcap", "loco_louvre", "loco_panel",
             "loco_radiator", "loco_exhaust", "loco_fan")
    stage.dither(sc, True, *shell, amount=0.5)

    a = stage.cam((-24.0, 12.0, 19.0), (0.6, 2.25, 0), fov=38)
    b = stage.cam((-19.0, 10.4, 20.5), (1.4, 2.25, 0), fov=36)
    cam = stage.dolly(a, b, st / max(0.1, dur))
    stage.frame(c, sc, cam, st, speed=9.5, fog=(30, 130))
    stage.dither(sc, False, *shell)

    t_eng = k.word("v02", "engine") + 0.05
    t_gen = k.word("v02", "generator")
    t_elec = k.word("v02", "electricity")
    stage.pin(c, cam, (4.0, 2.42, 0.0), "ENGINE", dx=40, dy=-210,
              alpha=_fade(st, t_eng, 0.32),
              progress=clamp((st - t_eng) / 0.5))
    stage.pin(c, cam, (-3.5, 2.30, 0.0), "GENERATOR", dx=-120, dy=150,
              alpha=_fade(st, t_gen, 0.32),
              progress=clamp((st - t_gen) / 0.5))

    a3 = _fade(st, t_elec - 0.30, 0.30)
    if a3 > 0:
        p = stage.pin(c, cam, (-3.5, 1.95, 1.0), "CURRENT", dx=-215, dy=210,
                      alpha=a3, accent=CYAN,
                      progress=clamp((st - t_elec + 0.30) / 0.5))
        if p:
            c.glow(p, 62, CYAN, 0.40 * a3)
            c.circle(p, 8, fill=CYAN, alpha=a3)


# ---------------------------------------------------------------- shot 3

def s03_bogie(c: Canvas, k):
    """Down the frame to the bogies, then the motor beside the axle."""
    sc = stage.train_world(wagons=0, track_len=190)
    st, dur = k.st, k.dur
    t_motor = k.word("v04", "traction")
    t_bogie = k.word("v03", "bogies")

    cut = st >= t_motor
    if not cut:      # the whole machine first, then cut down to the bogie
        a = stage.cam((-27.0, 6.4, 14.0), (0.4, 2.10, 0.3), fov=36)
        b = stage.cam((-19.0, 4.6, 10.0), (-2.0, 1.70, 0.5), fov=38)
        cam = stage.dolly(a, b, st / max(0.1, t_motor))
    else:
        a = stage.cam((-14.2, 2.45, 6.5), (-5.2, 1.05, 0.66), fov=38)
        b = stage.cam((-10.6, 2.05, 5.3), (-5.2, 0.95, 0.68), fov=38)
        cam = stage.dolly(a, b, (st - t_motor) / max(0.4, dur - t_motor))
    stage.frame(c, sc, cam, st, speed=9.0, fog=(22, 88),
                hide=stage.open_up(sc) if cut else None)

    if cut:
        stage.pin(c, cam, (-5.3, 0.62, 0.76), "BOGIE", dx=-40, dy=170,
                  alpha=_fade(st, t_motor + 0.05, 0.3),
                  progress=clamp((st - t_motor) / 0.5))
    _ = t_bogie

    a2 = _fade(st, t_motor - 0.05, 0.35)
    if a2 > 0:
        p = stage.pin(c, cam, (-4.0, 0.60, 0.42), "TRACTION MOTOR", dx=-250,
                      dy=-130, alpha=a2,
                      progress=clamp((st - t_motor + 0.05) / 0.55))
        if p:
            c.glow(p, 56, AMBER, 0.38 * a2)
    t_axle = k.word("v04", "axle")
    stage.pin(c, cam, (-5.28, 0.62, 0.92), "AXLE", dx=126, dy=110, size=32,
              alpha=_fade(st, t_axle + 0.10, 0.3),
              progress=clamp((st - t_axle) / 0.45))


# ---------------------------------------------------------------- shot 4

def s04_steel(c: Canvas, k):
    """Wheels only: steel meeting steel, in slow motion."""
    sc = stage.train_world(wagons=0, track_len=190)
    st, dur = k.st, k.dur
    hide = stage.open_up(sc)
    t_mag = k.word("v06", "contact") - 0.20
    if st < t_mag:
        a = stage.cam((-19.5, 3.40, 7.9), (-5.30, 0.62, 0.70), fov=31)
        b = stage.cam((-15.2, 2.85, 6.5), (-5.30, 0.62, 0.70), fov=32)
        cam = stage.dolly(a, b, st / max(0.1, t_mag))
    else:
        a = stage.cam((-13.4, 2.15, 5.6), (-5.10, 0.66, 0.72), fov=33)
        b = stage.cam((-10.9, 1.95, 4.9), (-5.05, 0.64, 0.72), fov=34)
        cam = stage.dolly(a, b, (st - t_mag) / max(0.4, dur - t_mag))
    stage.frame(c, sc, cam, st, speed=1.6, fog=(18, 70), hide=hide)

    a1 = _fade(st, 0.15, 0.45)
    if a1 > 0:
        p = stage.pin(c, cam, (-5.0, 0.62, 0.74), "STEEL ON STEEL", dx=-30,
                      dy=-320, alpha=a1, progress=clamp((st - 0.15) / 0.6))
        if p:
            c.circle(p, 21, outline=AMBER, width=2.2, alpha=0.5 * a1)

    a2 = _fade(st, t_mag, 0.45)
    if a2 > 0:
        c.inset((c.w / 2, 1148), 116 * ease_out(clamp((st - t_mag) / 0.5)),
                lambda cc, rr: _patch(cc, st), bg="#0C141B")
        tag(c, "6 TONNES · ONE SPOT", (c.w / 2, 1012), size=30, align="center",
            alpha=a2 * clamp((st - t_mag - 0.35) / 0.3))


def _patch(c: Canvas, st: float):
    """Six tonnes on a patch smaller than a coin."""
    r = 96
    cx, cy = c.w / 2, c.h / 2
    c.circle((cx, cy), r, fill="#151F27", alpha=1)
    c.circle((cx, cy), r, outline="#3A4C5C", width=2.5, alpha=0.9)
    p = 9 + 2.2 * math.sin(st * 3.0)
    c.line([(cx - r * 1.5, cy), (cx + r * 1.5, cy)], width=1.4, color="#5C7183",
           alpha=0.45, dash=6, gap=6)
    c.circle((cx, cy), p + 13, fill=PAL["accent"], alpha=0.20)
    c.circle((cx, cy), p, fill=PAL["accent"], alpha=0.95)


# ---------------------------------------------------------------- shot 5

def s05_taper(c: Canvas, k):
    """One wheelset on the rails; the cone does the steering."""
    sc = stage.wheelset_world()
    st, dur = k.st, k.dur
    t_curve = k.word("v07", "curve")
    shift = 0.05 * smooth((st - t_curve + 0.4) / 1.4)
    for p in sc.parts:
        if p.name == "ws":
            p.t = (0.0, 0.0, shift)

    a = stage.cam((6.6, 1.85, 4.2), (-0.1, 0.60, 0.10), fov=36)
    b = stage.cam((4.9, 1.62, 3.3), (-0.1, 0.60, 0.10), fov=38)
    cam = stage.dolly(a, b, st / max(0.1, dur))
    stage.frame(c, sc, cam, st, speed=1.2, fog=(16, 64))

    a1 = _fade(st, 0.20, 0.45)
    stage.pin(c, cam, (0.0, 0.62, 0.80), "CONED TREAD", dx=-24, dy=-190,
              alpha=a1, progress=clamp((st - 0.20) / 0.5))
    stage.pin(c, cam, (0.0, 0.34, 0.86), "FLANGE", dx=-24, dy=170,
              alpha=0.9 * a1, size=30, accent=PAL["dim"],
              progress=clamp((st - 0.40) / 0.5))

    # the taper, exaggerated: the only way to see 1:20 at this size
    a2 = _fade(st, k.word("v07", "treads") + 0.10, 0.45)
    if a2 > 0:
        _cone_inset(c, (700, 424), 146, a2, st)

    a3 = _fade(st, k.word("v08", "seatbelt") - 0.15, 0.4)
    if a3 > 0:
        hookcard(c, "THE FLANGE IS", 1680, a3, 44)
        hookcard(c, "THE SEATBELT", 1734, a3, 44, color=AMBER)


def _cone_inset(c: Canvas, cxy, r, alpha, st, R=None):
    """A wheel tread drawn flat-on, cone exaggerated, riding its rail."""
    if alpha <= 0.01:
        return

    def draw(cc: Canvas, rr):
        cx, cy = cc.w / 2, cc.h / 2
        w = cc.w
        # rail head
        cc.rrect((cx - w * 0.44, cy + 22, cx + w * 0.44, cy + 46), r=3,
                 fill="#2E3D4A", alpha=1)
        # tread: a shallow wedge, drawn at 20x the real slope
        x0, x1 = cx - w * 0.34, cx + w * 0.30
        cc.poly([(x0, cy + 22), (x1, cy - 2), (x1, cy - 30), (x0, cy + 6)],
                fill="#3B4E5E", alpha=1)
        cc.poly([(x0, cy + 22), (x1, cy - 2), (x1, cy - 30), (x0, cy + 6)],
                outline=AMBER, width=2.2, alpha=0.85)
        # flange
        cc.poly([(x1, cy - 2), (x1 + w * 0.10, cy - 16), (x1 + w * 0.08, cy + 6),
                 (x1, cy + 22)], fill="#4C6274", alpha=1)
        cc.poly([(x1, cy - 2), (x1 + w * 0.10, cy - 16), (x1 + w * 0.08, cy + 6),
                 (x1, cy + 22)], outline="#8FA3B4", width=1.8, alpha=0.7)
        # contact
        k = clamp((st % 3.0) / 0.6)
        cc.circle((x1 - w * 0.10, cy + 16), 6, fill=PAL["accent"], alpha=0.9)
        cc.text("1:20", (x1 - w * 0.12, cy - 8), size=26, color=PAL["ink"],
                anchor="ls", bold=True, tracking=1.5, alpha=0.95)
        cc.text("RAIL", (cx - w * 0.42, cy + 84), size=26, color=PAL["dim"],
                anchor="ls", bold=True, tracking=2.4, alpha=0.85)
        _ = k

    c.inset(cxy, r, draw, bg="#0C141B")


# ---------------------------------------------------------------- shot 6

def s06_brake(c: Canvas, k):
    """Air pressure holds the brakes off. Lose it and they clamp."""
    sc = stage.brake_world()
    st, dur = k.st, k.dur
    t_lose = k.word("v09", "losing") - 0.2

    # the shoes close as the pressure goes
    close = smooth((st - t_lose) / 0.55) if st > t_lose else 0.0
    for p in sc.parts:
        if "_shoe" in p.name:
            side = 1 if p.t[2] > 0 else -1
            p.t = (p.t[0], p.t[1], side * (0.90 - 0.055 * close))

    a = stage.cam((-15.5, 2.40, 6.8), (-5.30, 0.78, 0.70), fov=33)
    b = stage.cam((-12.5, 2.00, 5.6), (-5.30, 0.74, 0.70), fov=34)
    cam = stage.dolly(a, b, st / max(0.1, dur))
    stage.frame(c, sc, cam, st, speed=7.0 * (1 - 0.74 * close), fog=(18, 66),
                hide=stage.open_up(sc))

    a1 = _fade(st, 0.2, 0.45)
    stage.pin(c, cam, (-4.03, 0.62, 0.80), "BRAKE SHOE", dx=-40, dy=-200,
              alpha=a1, progress=clamp((st - 0.2) / 0.5))
    a2 = _fade(st, k.word("v09", "pressure") - 0.1, 0.4)
    a3 = _fade(st, t_lose + 0.1, 0.3)
    if a2 > 0 and a3 < 0.98:
        tag(c, "PRESSURE HOLDS THEM OFF", (c.w / 2, 1256), size=30,
            align="center", alpha=a2 * (1 - a3), color=PAL["dim"])
    if a3 > 0:
        tag(c, "NO PRESSURE · BRAKES ON", (c.w / 2, 1256), size=30,
            align="center", alpha=a3, color=AMBER)


# ---------------------------------------------------------------- shot 7

def s07_closing(c: Canvas, k):
    """Payoff: the whole thing, running, in dusk."""
    sc = stage.train_world(wagons=3, track_len=260)
    st, dur = k.st, k.dur
    a = stage.cam((-42.0, 7.0, 24.0), (0.0, 2.0, 0), fov=30)
    b = stage.cam((-56.0, 9.5, 32.0), (-1.0, 1.9, 0), fov=29)
    cam = stage.dolly(a, b, st / max(0.1, dur))
    stage.frame(c, sc, cam, st, speed=10.0, fog=(40, 190),
                near="#0A1016", far="#1C2A36", haze="#3A2C1E",
                haze_strength=0.30, shadow=(-10.4, 56.0))

    a1 = _fade(st, 0.25, 0.5, dur - 2.6)
    if a1 > 0:
        hookcard(c, "STEEL · CURRENT · AIR", 336, a1, 50)
        rule(c, 380, 120, 0.8 * a1)
