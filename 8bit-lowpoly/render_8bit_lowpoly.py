#!/usr/bin/env python3
"""PIXO — The Last Save Point. A 24s 8-bit x low-poly cartoon drawn with code.

Render pipeline (same idea as the repo's other videos, new art style):
  * the world + PIXO are drawn on a tiny 180x320 canvas with Pillow
    polygons/rectangles snapped to a pixel grid (8-bit crunch),
  * every surface is flat triangles in 2-3 tones (low-poly),
  * the tiny frame is upscaled 4x with NEAREST to 720x1280,
  * chunky HUD panels + text are drawn crisp on top at final size.

Usage:
  python render_8bit_lowpoly.py              # full video -> output/pixo-8bit-lowpoly.mp4
  python render_8bit_lowpoly.py --preview    # single frames at key timestamps -> output/preview/
"""
from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

import pixo
from pixo import PAL

HERE = Path(__file__).parent
OUT = HERE / "output"
LW, LH = 180, 320          # low-res "console" canvas
SCALE = 4
W, H = LW * SCALE, LH * SCALE
FPS = 24
TOTAL = 24.0
GY = 274                   # ground (grass top) in low-res coords

BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def font(size, mono=False):
    return ImageFont.truetype(MONO if mono else BOLD, size)


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def ease_out(t):
    return 1 - (1 - clamp(t)) ** 3


def ease_io(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def pop(t, dur=0.7):
    """Ease-out-back pop-in: 0 -> overshoot -> settles at 1."""
    if t <= 0:
        return 0.0
    if t >= dur:
        return 1.0
    x = t / dur
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


# ------------------------------------------------------------------ background
_STARS = [(random.Random(1000 + i).randint(0, LW - 1), random.Random(2000 + i).randint(4, 150),
           random.Random(3000 + i).choice([1, 1, 2]), i % 3) for i in range(80)]
_CLOUDS = [(random.Random(4000 + i).randint(0, 260), random.Random(5000 + i).randint(18, 88),
            random.Random(6000 + i).randint(14, 26)) for i in range(6)]


def draw_sky(ld, t, scroll):
    # flat dithered bands (no gradients — 8-bit style)
    bands = 10
    for i in range(bands):
        f = i / (bands - 1)
        c = tuple(int(PAL["night"][k] + (PAL["sky3"][k] - PAL["night"][k]) * f * 0.55) for k in range(3))
        ld.rectangle([0, int(LH * i / bands), LW, int(LH * (i + 1) / bands) + 1], fill=c)
    # sparse dither rows
    for y in range(8, 200, 8):
        off = (y // 8) % 2 * 4
        for x in range(off, LW, 8):
            if (x * 3 + y * 7) % 11 == 0:
                ld.point((x, y), fill=(150, 160, 210))
    # twinkling stars
    fr = int(t * 24) // 9
    for (x, y, s, ph) in _STARS:
        if (fr + ph) % 3 == 0:
            continue
        ld.rectangle([x, y, x + s - 1, y + s - 1], fill=PAL["cream"])
    # faceted moon (top right, barely parallaxes)
    mx, my, r = 150 - int(scroll * 0.04) % 20, 40, 13
    pts = [(mx + r * math.cos(a), my + r * math.sin(a)) for a in [i * math.pi / 8 for i in range(16)]]
    ld.polygon(pts, fill=PAL["cream"])
    ld.polygon([(mx, my - r), (mx + r * 0.35, my), (mx, my + r)], fill=(232, 214, 170))
    ld.rectangle([mx - 6, my - 3, mx - 3, my], fill=(232, 214, 170))
    # blocky pixel clouds
    for (wx, cy, cw) in _CLOUDS:
        x = int((wx - scroll * 0.25) % (LW + 60)) - 30
        ld.rectangle([x, cy, x + cw, cy + 5], fill=(96, 106, 168))
        ld.rectangle([x + 4, cy - 4, x + cw - 6, cy + 1], fill=(120, 130, 192))
        ld.rectangle([x, cy + 4, x + cw, cy + 6], fill=(74, 84, 138))


def draw_peaks(ld, base_y, period, h1, h2, scroll, col_main, col_facet):
    """Repeating low-poly triangle mountains with a darker facet per peak."""
    off = int(scroll) % period
    x = -off - period
    i = 0
    while x < LW + period:
        h = h1 if i % 2 == 0 else h2
        peak = (x + period // 2, base_y - h)
        ld.polygon([(x, base_y), (x + period, base_y), peak], fill=col_main)
        ld.polygon([peak, (x + period, base_y), (x + period * 3 // 4, base_y - h * 0.35)], fill=col_facet)
        x += period
        i += 1


def draw_ground(ld, scroll, gap=None):
    """Grass + dirt strip; optional chasm (screen x0,x1) with crystal shards."""
    gy = GY
    ld.rectangle([0, gy, LW, gy + 5], fill=PAL["grass"])
    ld.rectangle([0, gy + 5, LW, LH], fill=PAL["dirt"])
    # scrolling grass ticks + dirt blocks
    for x in range(-12, LW + 12, 12):
        sx = x - int(scroll) % 12
        ld.rectangle([sx, gy, sx + 5, gy + 4], fill=PAL["grass_sh"])
        ld.rectangle([sx + 3, gy + 12, sx + 8, gy + 15], fill=PAL["dirt_sh"])
        ld.rectangle([sx + 7, gy + 30, sx + 11, gy + 33], fill=PAL["dirt_sh"])
    if gap:
        gx0, gx1 = gap
        ld.rectangle([gx0, gy, gx1, LH], fill=PAL["night"])
        ld.rectangle([gx0, gy, gx0 + 2, LH], fill=PAL["rock3"])
        ld.rectangle([gx1 - 2, gy, gx1, LH], fill=PAL["rock3"])
        # glowing shards at the pit bottom
        for i, fx in enumerate((0.2, 0.45, 0.7, 0.88)):
            bx = gx0 + (gx1 - gx0) * fx
            ld.polygon([(bx - 2, LH - 2), (bx, LH - 9 - (i % 3) * 3), (bx + 2, LH - 2)], fill=PAL["crystal_sh"])
        # grass lips overhanging the edge
        ld.rectangle([gx0 - 3, gy, gx0 + 2, gy + 4], fill=PAL["grass"])
        ld.rectangle([gx1 - 2, gy, gx1 + 3, gy + 4], fill=PAL["grass"])


def draw_backdrop(ld, t, scroll):
    draw_sky(ld, t, scroll)
    draw_peaks(ld, 244, 64, 52, 34, scroll * 0.18, PAL["rock3"], PAL["rock2"])
    draw_peaks(ld, 262, 96, 26, 17, scroll * 0.42, PAL["hill2"], PAL["hill1"])


# ------------------------------------------------------------------ blink/breath
def blink_open(t, period=3.9, phase=0.0):
    c = (t + phase) % period
    return not (c > period - 0.13)


def breathe(t, base=1.0, freq=0.85):
    return base + 0.018 * math.sin(t * 2 * math.pi * freq)


# ------------------------------------------------------------------ final-res panels
def panel(fd, x, y, w, h, fill=PAL["night"], border=PAL["gold"], bw=5):
    fd.rectangle([x, y, x + w, y + h], fill=border)
    fd.rectangle([x + bw, y + bw, x + w - bw, y + h - bw], fill=fill)
    # chunky corner pixels
    for cx, cy in ((x, y), (x + w - 12, y), (x, y + h - 12), (x + w - 12, y + h - 12)):
        fd.rectangle([cx, cy, cx + 12, cy + 12], fill=border)


def text_c(fd, y, s, fnt, color, stroke=0, stroke_fill=None):
    fd.text((W // 2, y), s, font=fnt, fill=color, anchor="mm",
            stroke_width=stroke, stroke_fill=stroke_fill or PAL["night"])


def bubble(fd, x, y, lines, fnt, tail=(0, 0)):
    """Pixel speech bubble (cream, navy border) with stepped tail. Returns height."""
    widths = [fd.textlength(ln, font=fnt) for ln in lines]
    w = int(max(widths)) + 56
    h = len(lines) * 46 + 36
    x = max(14, min(x, W - w - 14))
    # tail
    tx, ty = tail
    fd.polygon([(tx - 28, y + h - 4), (tx + 36, y + h - 4), (tx, ty)], fill=PAL["cream"],
               outline=PAL["night"], width=6)
    fd.rectangle([x, y, x + w, y + h], fill=PAL["night"], outline=PAL["cream"], width=5)
    fd.rectangle([x + 7, y + 7, x + w - 7, y + h - 7], fill=PAL["cream"])
    for i, ln in enumerate(lines):
        fd.text((x + w // 2, y + 32 + i * 46), ln, font=fnt, fill=PAL["night"], anchor="mm")
    return h


# ================================================================== scenes
def scene_title(ld, t):
    draw_backdrop(ld, t, 0)
    draw_ground(ld, 0)
    # PIXO pops in then waves
    p = pop(t, 0.75)
    u = 3.7 * max(0.05, p)
    eyes = "happy" if t > 1.15 else ("open" if blink_open(t) else "blink")
    arms = "wave" if t > 1.0 else "down"
    mouth = "open" if t > 1.15 else "smile"
    bounce = 0.05 * math.sin(t * 7) if t > 1.0 else 0.0
    pixo.draw_pixo_front(ld, 90, GY + 6, u, {
        "eyes": eyes, "mouth": mouth, "arms": arms, "squash": breathe(t) + bounce,
        "cape": 0.5 * math.sin(t * 2.2), "scarf": 0.5 * math.cos(t * 2.6)})
    for (x, y, r) in [(30, 120 + int(3 * math.sin(t * 2)), 4), (152, 96, 3), (140, 170, 3)]:
        if int(t * 2) % 2 == 0:
            pixo.draw_sparkle(ld, x, y, r)


def overlay_title(fd, t):
    a = pop(t - 0.25, 0.7)
    if a > 0:
        y = int(150 - (1 - a) * 40)
        text_c(fd, y, "PIXO", font(int(104 * a) + 1), PAL["gold"], stroke=10)
    if t > 0.9:
        a2 = pop(t - 0.9, 0.6)
        if a2 > 0:
            w2, h2 = int(520 * a2), 64
            panel(fd, (W - w2) // 2, 235, w2, h2)
            fd.text((W // 2, 235 + h2 // 2), "THE LAST SAVE POINT", font=font(34, mono=True),
                    fill=PAL["cream"], anchor="mm")
    if t > 1.6:
        text_c(fd, 345, "8-BIT  x  LOW-POLY  ADVENTURE", font(26, mono=True), PAL["crystal"])


def scene_meet(ld, t):
    scroll = (t - 3.2) * 6
    draw_backdrop(ld, t, scroll)
    draw_ground(ld, scroll)
    lt = t - 3.2
    talking = lt > 0.7
    mouth = ("open" if int(t / 0.16) % 2 == 0 else "smile") if talking else "smile"
    eyes = "happy" if int(t / 0.95) % 2 else ("open" if blink_open(t, 3.4, 1.0) else "blink")
    arms = "wave" if lt < 1.5 else "down"
    pixo.draw_pixo_front(ld, 62, GY + 4, 3.1, {
        "eyes": eyes, "mouth": mouth, "arms": arms, "squash": breathe(t, 1.0, 1.1),
        "cape": 0.4 * math.sin(t * 2), "scarf": 0.4 * math.sin(t * 2.6 + 1)})
    # save crystal prop on the right
    pixo.draw_crystal(ld, 148, GY - 26, 40, 52)
    ld.polygon([(128, GY), (168, GY), (158, GY - 8), (138, GY - 8)], fill=PAL["rock2"])
    # rising hearts
    for i in range(4):
        hy = GY - 118 - ((t * 13 + i * 31) % 66)
        hx = 52 + (i * 17) + int(4 * math.sin(t * 2 + i))
        pixo.draw_heart(ld, hx, hy, 4.5)


def overlay_meet(fd, t):
    lt = t - 3.2
    lines_all = []
    if lt < 1.6:
        lines_all = ["HI! I'M PIXO!"]
    elif lt < 2.9:
        lines_all = ["I GUARD THE LAST", "SAVE POINT!"]
    else:
        lines_all = ["READY?", "PRESS START!"]
    # typewriter reveal
    joined = " ".join(lines_all)
    n = int(clamp((lt - (0.0 if lt < 1.6 else 0.0)) / 0.9) * len(joined)) if lt < 1.6 else len(joined)
    if lt >= 1.6:
        n = int(clamp((lt - 1.6) / 0.7) * len(joined)) if lt < 2.9 else len(joined)
    if lt >= 2.9:
        n = int(clamp((lt - 2.9) / 0.55) * len(joined))
    shown, remaining = [], n
    for ln in lines_all:
        if remaining <= 0:
            break
        shown.append(ln[:remaining])
        remaining -= len(ln) + 1
    if shown and all(shown):
        bubble(fd, 150, 465, shown, font(36, mono=True), tail=(295, 648))


# ---- adventure (run + jump)
RUN_V = 62.0
GAP = (275.0, 323.0)
JUMP_T0 = 7.0 + (GAP[0] - 65) / RUN_V     # take-off moment (PIXO world x = 65 + v*t')
JUMP_AIR = 0.92
COINS = [(285.0, GY - 15), (299.0, GY - 24), (313.0, GY - 15)]


def scene_adventure(ld, t):
    lt = t - 7.0
    scroll = lt * RUN_V
    draw_backdrop(ld, t, scroll)
    gap_screen = (GAP[0] - scroll + 30, GAP[1] - scroll + 30)
    draw_ground(ld, scroll, gap=gap_screen if gap_screen[1] > 0 and gap_screen[0] < LW else None)
    # coins over the gap
    for i, (wx, cy) in enumerate(COINS):
        sx = wx - scroll + 30
        tc = 7.0 + (wx - 65) / RUN_V
        if t < tc and -10 < sx < LW + 10:
            pixo.draw_coin(ld, sx, cy, 5, math.cos(t * 7 + i * 1.3))
            if abs(t - tc) < 0.12:
                pixo.draw_sparkle(ld, sx, cy, 8)
    # PIXO state
    air = 0.0
    if JUMP_T0 <= t <= JUMP_T0 + JUMP_AIR:
        air = (t - JUMP_T0) / JUMP_AIR
        jump_h = 36 * 4 * air * (1 - air)
        legs, lean, squash = "jump", 1.2, 1.09 if air < 0.45 else 1.0
        eyes, mouth = "happy", "open"
    elif t > JUMP_T0 + JUMP_AIR:  # just landed
        jump_h = 0
        if t < JUMP_T0 + JUMP_AIR + 0.22:
            legs, lean, squash, eyes, mouth = "land", 0.5, 0.82, "open", "wow"
        else:
            legs, lean, squash, eyes, mouth = None, 1.8, 1.0, "open", "grin"
    else:
        jump_h, legs, lean, squash, eyes, mouth = 0, None, 1.8, 1.0, "open", "grin"
    if legs is None:
        phase = int(lt * 9) % 4
        legs = f"run{phase}"
        cw = phase % 2
        bob = abs(math.sin(lt * 9 * math.pi / 2)) * -2
    else:
        cw = 1
        bob = 0
    if not blink_open(t, 4.6, 2.0) and air == 0.0 and legs != "land":
        eyes = "blink"
    pixo.draw_pixo_side(ld, 95, GY - jump_h + bob, 3.0, {
        "legs": legs, "lean": lean, "cape_wave": cw, "scarf_wave": cw,
        "eyes": eyes, "mouth": mouth, "squash": squash})
    # running dust (analytic puffs behind feet, not while airborne)
    if air == 0.0:
        for k in range(1, 14):
            ts = 7.12 + k * 0.24
            age = t - ts
            if 0 <= age < 0.45 and ts < JUMP_T0:
                ld.rectangle([88 - age * 26, GY - 3 - age * 6, 92 - age * 26, GY - age * 6], fill=(196, 178, 140))
    # landing burst
    tland = JUMP_T0 + JUMP_AIR
    if 0 <= t - tland < 0.5:
        dt = t - tland
        for i in range(8):
            ang = math.pi * (i / 7)  # fan upward
            vx, vy = math.cos(ang) * 26, -math.sin(ang) * 30
            px = 95 + vx * dt * (1 if i % 2 else -0.7)
            py = GY - 2 + vy * dt + 40 * dt * dt
            s = max(1, 3 - int(dt * 6))
            ld.rectangle([px - s, py - s, px + s, py + s], fill=PAL["cream"] if i % 2 else (196, 178, 140))


def overlay_adventure(fd, t):
    got = sum(1 for (wx, cy) in COINS if 7.0 + (wx - 65) / RUN_V < t)
    panel(fd, W - 196, 26, 170, 62, fill=PAL["night"], border=PAL["gold"], bw=4)
    fd.ellipse([W - 178, 40, W - 144, 74], fill=PAL["coin"], outline=PAL["coin_sh"], width=4)
    fd.text((W - 104, 57), f"x {got:02d}", font=font(36, mono=True), fill=PAL["cream"], anchor="mm")
    # +10 popups
    for (wx, cy) in COINS:
        tc = 7.0 + (wx - 65) / RUN_V
        if 0 <= t - tc < 0.55:
            a = 1 - (t - tc) / 0.55
            y = 975 - int((t - tc) * 130)
            fd.text((455, y), "+10", font=font(34, mono=True), fill=PAL["gold"], anchor="mm",
                    stroke_width=5, stroke_fill=PAL["night"])


def scene_think_slash(ld, t):
    scroll = 120
    draw_backdrop(ld, t, scroll)
    draw_ground(ld, scroll)
    lt = t - 12.5
    # glitch bug block (jitters until slashed at ~14.75)
    hit_t = 14.75
    cells = [(cxr, cyr) for cxr in range(5) for cyr in range(6)
             if (cxr + cyr * 2) % 7 != 0]
    bx, by, cs = 132, 150, 9
    if t < hit_t:
        for i, (cxr, cyr) in enumerate(cells):
            jx = int(1.6 * math.sin(t * 31 + i * 1.7))
            jy = int(1.6 * math.cos(t * 27 + i * 2.3))
            col = [PAL["cap"], PAL["crystal"], PAL["gold"], PAL["cape_lt"]][i % 4]
            ld.rectangle([bx + cxr * cs + jx, by + cyr * cs + jy, bx + cxr * cs + cs - 2 + jx, by + cyr * cs + cs - 2 + jy], fill=col)
        ld.rectangle([bx + 14, by + 18, bx + 30, by + 26], fill=PAL["white"])  # eye glitch
        ld.rectangle([bx + 19, by + 21, bx + 25, by + 24], fill=PAL["night"])
    else:
        dt = t - hit_t
        for i, (cxr, cyr) in enumerate(cells):
            ang = i * 2.39996
            vx, vy = math.cos(ang) * (18 + (i * 13) % 26), math.sin(ang) * (14 + (i * 7) % 20) - 12
            px = bx + cxr * cs + vx * dt
            py = by + cyr * cs + vy * dt + 55 * dt * dt
            if dt < 0.8:
                col = [PAL["cap"], PAL["crystal"], PAL["gold"], PAL["cape_lt"]][i % 4]
                s = max(1, cs - 2 - int(dt * 8))
                ld.rectangle([px, py, px + s, py + s], fill=col)
    # PIXO phases
    if lt < 1.3:        # think
        pose = {"eyes": "open", "look": (0.55, -0.4), "mouth": "flat", "brows": "raised",
                "arms": "think", "squash": breathe(t, 0.98, 0.8)}
    elif lt < 1.7:      # ah-ha!
        pose = {"eyes": "open", "look": (0.7, 0), "mouth": "wow", "arms": "point",
                "squash": 1.06}
    elif lt < 2.7:      # SLASH
        sweep = ease_io(clamp((t - 14.2) / 0.5))
        pose = {"eyes": "open", "mouth": "grin", "arms": "sword",
                "sword_angle": -78 + sweep * 156, "squash": 0.96}
    else:               # celebrate the fix
        bounce = 0.03 * abs(math.sin(t * 9))
        pose = {"eyes": "happy", "mouth": "grin", "arms": "cheer", "legs": "cheer",
                "squash": breathe(t, 1.0, 2.2) + bounce}
    g = pixo.draw_pixo_front(ld, 66, GY + 4, 3.1, pose)
    # slash swoosh dashes while sweeping
    if 2.7 > lt >= 1.7 and 14.2 < t < 14.85:
        hx, hy = g(18.4, 26.2)
        for adeg in range(12, 85, 16):
            a = math.radians(adeg - 90)
            x1, y1 = hx + 24 * math.cos(a), hy + 24 * math.sin(a)
            x2, y2 = hx + 33 * math.cos(a), hy + 33 * math.sin(a)
            ld.line([x1, y1, x2, y2], fill=PAL["crystal"], width=3)


def overlay_think_slash(fd, t):
    lt = t - 12.5
    # "?" thought chip
    if 0.25 < lt < 1.35:
        a = pop(lt - 0.25, 0.45)
        s = int(64 * max(0.05, a)) + 1
        bob = int(5 * math.sin(t * 6))
        fd.text((330, 565 + bob), "?", font=font(s), fill=PAL["gold"], anchor="mm",
                stroke_width=10, stroke_fill=PAL["night"])
    if 1.3 <= lt < 1.75:
        fd.text((330, 565), "!", font=font(84), fill=PAL["cap"], anchor="mm",
                stroke_width=10, stroke_fill=PAL["cream"])
    if t > 15.35:
        a = pop(t - 15.35, 0.55)
        if a > 0:
            w2, h2 = int(520 * a), 80
            panel(fd, (W - w2) // 2, 240, w2, h2, fill=PAL["night"], border=PAL["crystal"], bw=5)
            if a > 0.5:
                fd.text((W // 2, 240 + h2 // 2), "GLITCH DOWN!", font=font(44, mono=True),
                        fill=PAL["cream"], anchor="mm")


def scene_levelup(ld, t):
    draw_backdrop(ld, t, 240)
    # rotating low-poly rays behind the crystal (ground drawn over their tails)
    cxr, cyr = 136, GY - 34
    for i in range(12):
        a0 = math.radians(t * 14 + i * 30)
        a1 = a0 + math.radians(9)
        col = PAL["coin"] if i % 2 else PAL["coin_sh"]
        ld.polygon([(cxr, cyr), (cxr + 62 * math.cos(a0), cyr + 62 * math.sin(a0)),
                    (cxr + 62 * math.cos(a1), cyr + 62 * math.sin(a1))], fill=col)
    draw_ground(ld, 240)
    ld.polygon([(108, GY), (164, GY), (154, GY - 9), (118, GY - 9)], fill=PAL["rock2"])
    # crystal pulses brighter in a 2-frame blink pattern
    pixo.draw_crystal(ld, cxr, cyr, 34, 66)
    if int(t * 4) % 2 == 0:
        pixo.draw_sparkle(ld, cxr - 20, cyr - 30, 6)
        pixo.draw_sparkle(ld, cxr + 22, cyr + 6, 5)
    else:
        pixo.draw_sparkle(ld, cxr + 18, cyr - 36, 6)
    # PIXO celebrating, bouncing
    bounce = abs(math.sin(t * 7))
    pixo.draw_pixo_front(ld, 58, GY + 4 - bounce * 3, 3.1, {
        "eyes": "happy", "mouth": "grin", "arms": "cheer", "legs": "cheer",
        "squash": 1.0 + 0.06 * bounce, "cape": 0.5 * math.sin(t * 5), "scarf": 0.5 * math.cos(t * 6)})
    # confetti (analytic falling pixel squares)
    cols = [PAL["cap"], PAL["gold"], PAL["crystal"], PAL["grass"], PAL["cape_lt"], PAL["pink"]]
    for i in range(26):
        fx = (i * 53) % (LW + 10) - 5
        fy = int((t * (26 + (i % 5) * 5) + i * 61) % (LH + 16)) - 8
        wob = int(3 * math.sin(t * 3 + i * 1.3))
        ld.rectangle([fx + wob, fy, fx + wob + 3, fy + 5], fill=cols[i % len(cols)])


def overlay_levelup(fd, t):
    lt = t - 16.5
    if lt > 0.6:
        a = pop(lt - 0.6, 0.65)
        if a > 0:
            text_c(fd, 305, "LEVEL UP!", font(int(92 * a) + 1), PAL["gold"], stroke=11)
    if lt > 1.15:
        a2 = pop(lt - 1.15, 0.55)
        if a2 > 0:
            w2, h2 = int(380 * a2), 62
            panel(fd, (W - w2) // 2, 382, w2, h2, fill=PAL["night"], border=PAL["grass"])
            if a2 > 0.5:
                fd.text((W // 2, 382 + h2 // 2), "GAME SAVED!", font=font(36, mono=True),
                        fill=PAL["cream"], anchor="mm")


def scene_end(ld, t):
    draw_backdrop(ld, t, 60)
    draw_ground(ld, 60)
    eyes0 = "open" if blink_open(t, 3.3, 0.4) else "blink"
    pixo.draw_pixo_front(ld, 44, GY + 8, 2.4, {"eyes": eyes0, "mouth": "smile", "squash": breathe(t)})
    pixo.draw_pixo_front(ld, 90, GY + 8, 2.4, {"eyes": "happy", "mouth": "open", "arms": "wave",
                                                  "squash": breathe(t, 1.0, 1.3)})
    pixo.draw_pixo_front(ld, 136, GY + 8, 2.4, {"eyes": "open", "mouth": "grin", "arms": "sword",
                                                  "sword_angle": -16, "squash": breathe(t, 1.0, 0.7)})
    for (x, y, r) in [(24, 150, 4), (160, 130, 3), (90, 110, 3)]:
        if int(t * 2 + x) % 3:
            pixo.draw_sparkle(ld, x, y, r)


def overlay_end(fd, t):
    text_c(fd, 165, "PIXO", font(96), PAL["gold"], stroke=10)
    text_c(fd, 245, "EPISODE 1  •  COMING SOON", font(32, mono=True), PAL["cream"])
    panel(fd, (W - 500) // 2, 1165, 500, 66, fill=PAL["night"], border=PAL["crystal"], bw=4)
    fd.text((W // 2, 1198), "DRAWN 100% WITH CODE", font=font(30, mono=True), fill=PAL["cream"], anchor="mm")


# ================================================================== frame assembly
def render_frame(t):
    low = Image.new("RGB", (LW, LH), PAL["night"])
    ld = ImageDraw.Draw(low)
    if t < 3.2:
        scene_title(ld, t)
    elif t < 7.0:
        scene_meet(ld, t)
    elif t < 12.5:
        scene_adventure(ld, t)
    elif t < 16.5:
        scene_think_slash(ld, t)
    elif t < 20.5:
        scene_levelup(ld, t)
    else:
        scene_end(ld, t)
    img = low.resize((W, H), Image.NEAREST)
    fd = ImageDraw.Draw(img)
    # subtle CRT scanlines
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for y in range(0, H, 4):
        od.line([(0, y), (W, y)], fill=(10, 10, 30, 26))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    fd = ImageDraw.Draw(img)
    if t < 3.2:
        overlay_title(fd, t)
    elif t < 7.0:
        overlay_meet(fd, t)
    elif t < 12.5:
        overlay_adventure(fd, t)
    elif t < 16.5:
        overlay_think_slash(fd, t)
    elif t < 20.5:
        overlay_levelup(fd, t)
    else:
        overlay_end(fd, t)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="render still frames only")
    args = ap.parse_args()

    if args.preview:
        prev = OUT / "preview"
        prev.mkdir(parents=True, exist_ok=True)
        for t in [1.6, 4.6, 6.4, 8.6, 10.5, 11.35, 13.2, 14.55, 15.9, 18.2, 19.6, 22.5]:
            p = prev / f"frame_{t:05.2f}s.png"
            render_frame(t).save(p)
            print("preview", p.name)
        return

    OUT.mkdir(parents=True, exist_ok=True)
    out_path = OUT / "pixo-8bit-lowpoly.mp4"
    n = int(TOTAL * FPS)
    writer = imageio_ffmpeg.write_frames(
        str(out_path), (W, H), fps=FPS, codec="libx264", pix_fmt_in="rgb24",
        output_params=["-crf", "17", "-movflags", "+faststart"])
    writer.send(None)  # seed the generator (spawns ffmpeg)
    try:
        for i in range(n):
            writer.send(render_frame(i / FPS).tobytes())
            if i % 48 == 0:
                print(f"frame {i}/{n}")
    finally:
        writer.close()
    print("wrote", out_path)


if __name__ == "__main__":
    main()
