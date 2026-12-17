#!/usr/bin/env python3
"""PIXO Level 1 — Cave of Variations: a Mario-like platformer explainer.

PIXO (now BIGGER — u=4.2, ~45% of frame height) runs through a side-scrolling
level while a recorded voice explains how to study the variations of
f(x) = x^2 - 4x + 3, one step per zone:

  zone 0  intro run + START sign
  zone 1  STEP 1 derive        (platforms to hop up)
  zone 2  STEP 2 f'(x) = 0     (coin arc, ? block, chasm jump)
  zone 3  STEP 3 sign of f'    (stairs up, − flag, + flag)
  zone 4  STEP 4 the minimum   (ride the parabola valley, vertex = −1)
  finale  LEVEL UP at the save crystal (front view) + end card

Sound: original chiptune + retro SFX synthesized in soundtrack.py, ducked
under the voice lines in audio/vo/line*.mp3 (recorded with generate_speech).
The timeline is built from the actual clip durations, and the bottom
caption bar highlights word-by-word in sync with the narration.

Usage:
  python render_pixo_level.py            -> output/pixo-level1-variations.mp4
  python render_pixo_level.py --preview  -> key frames in output/preview2/
"""
from __future__ import annotations

import argparse
import math
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

import pixo
import soundtrack
from pixo import PAL

HERE = Path(__file__).parent
OUT = HERE / "output"
VO_DIR = HERE / "audio" / "vo"
LW, LH = 180, 320
SCALE = 4
W, H = LW * SCALE, LH * SCALE
FPS = 24

BASE = 218                 # flat ground height (low-res y)
CHAR_U = 3.9               # side-view PIXO size (bigger; fits under chips on high platforms)
SCREEN_PX = 64             # PIXO screen x while running (low-res)
LEVEL_T0 = 4.2             # level scene starts (title scene before this)
X0, SPEED = 24.0, 118.0    # PIXO world start / run speed (low-res px/s)

BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def font(size, mono=False):
    return ImageFont.truetype(MONO if mono else BOLD, size)


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def smoothstep(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def pop(t, dur=0.55):
    if t <= 0:
        return 0.0
    if t >= dur:
        return 1.0
    x = t / dur
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def blink_open(t, period=4.2, phase=0.0):
    return ((t + phase) % period) < period - 0.13


# ------------------------------------------------------------------ timeline
DISPLAY = [
    "Hi! I'm PIXO, your guide today! We'll run through a level and learn to study the variations of a function, step by step. Press start, and let's go!",
    "Step 1 — DERIVE IT! f(x) = x\u00b2 \u2212 4x + 3. Differentiate term by term: 2x, \u22124. So f\u2032(x) = 2x \u2212 4.",
    "Step 2 — SET IT TO ZERO: 2x \u2212 4 = 0 \u2192 x = 2. Remember this number: it's where everything changes!",
    "Step 3 — THE SIGN: before 2, f\u2032(x) < 0, down! After 2, f\u2032(x) > 0, up! Minus, then plus!",
    "Step 4 — THE MINIMUM: f(2) = 4 \u2212 8 + 3 = \u22121. Down, then up! Minimum \u22121. Let's ride the parabola!",
    "Level complete! Decreasing, then increasing \u2014 minimum \u22121 at x = 2. Game saved! See you in the next level!",
]
STEP_CHIPS = [
    None,
    "STEP 1 \u00b7 DERIVE \u00b7 f\u2032(x)=2x\u22124",
    "STEP 2 \u00b7 ZERO \u00b7 x=2",
    "STEP 3 \u00b7 SIGN \u00b7 \u2212/+",
    "STEP 4 \u00b7 MIN f(2)=\u22121",
]


def probe_duration(path):
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    err = subprocess.run([exe, "-hide_banner", "-i", str(path)],
                         capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    if not m:
        raise RuntimeError(f"cannot probe {path}")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


class Timeline:
    def __init__(self):
        self.durs = [probe_duration(VO_DIR / f"line{i}.mp3") for i in range(6)]
        self.starts, self.ends = [], []
        s = 0.7
        for d in self.durs:
            self.starts.append(s)
            self.ends.append(s + d)
            s += d + 0.45
        self.finale_start = self.starts[5]
        self.total = self.ends[5] + 3.0
        # zone world-starts (zone i begins when clip i starts)
        self.zb = [X0] + [X0 + SPEED * (self.starts[i] - LEVEL_T0) for i in range(1, 6)]

    def t_at_x(self, x):
        return LEVEL_T0 + (x - X0) / SPEED

    def x_at(self, t):
        return X0 + SPEED * (t - LEVEL_T0)

    def clip_at(self, t):
        for i in range(6):
            if self.starts[i] - 0.05 <= t < self.ends[i] + 0.45:
                return i
        return None


TL = None  # built in main / preview


# ------------------------------------------------------------------ world geometry
def build_world(tl):
    """Returns (terrain segments, gap, coins, transitions, vertex_x)."""
    zb = tl.zb
    segs = []  # (x0, x1, top) raised platforms with smooth ramps
    for (a, b, top) in [(300, 344, BASE - 30), (380, 424, BASE - 52), (460, 504, BASE - 30),
                        (980, 1024, BASE - 30), (1060, 1104, BASE - 52), (1140, 1184, BASE - 30)]:
        segs.append((zb[1] + a, zb[1] + b, float(top)))
    gap = (zb[2] + 950, zb[2] + 1002)
    vertex_x = zb[4] + 950

    coins = []
    for dx in (350, 390, 430):
        coins.append((zb[0] + dx, BASE - 44))
    for (x0, x1, top) in segs:
        coins.append(((x0 + x1) / 2, top - 26))
    for dx in (650, 690, 730, 1400, 1440, 1480):
        coins.append((zb[1] + dx, BASE - 44))
    for i in range(5):
        coins.append((zb[2] + 250 + i * 40, BASE - 30 - 16 * math.sin(math.pi * i / 4)))
    for dx in (1080, 1120, 1160):
        coins.append((zb[2] + dx, BASE - 44))
    for dx, top in [(209, BASE - 10), (227, BASE - 20), (245, BASE - 30), (263, BASE - 40), (281, BASE - 50)]:
        coins.append((zb[3] + dx, top - 28))
    for dx in (340, 380, 420, 460):
        coins.append((zb[3] + dx, BASE - 50 - 28))
    for dx in range(550, 1400, 100):
        coins.append((zb[4] + dx, BASE + 38 * math.sin(math.pi * (dx - 350) / 1200) - 30))

    transitions = [gap, (zb[2] + 690, zb[2] + 716)]  # chasm + ?-block hop
    for (x0, x1, _top) in segs:
        transitions.append((x0 - 10, x0 + 10))
        transitions.append((x1 - 10, x1 + 10))
    for k in range(1, 6):  # stair edges (up and down)
        transitions.append((zb[3] + 200 + k * 18 - 8, zb[3] + 200 + k * 18 + 8))
    for k in range(1, 5):
        transitions.append((zb[3] + 520 + k * 18 - 8, zb[3] + 520 + k * 18 + 8))
    return segs, gap, coins, transitions, vertex_x


WORLD = None  # (segs, gap, coins, transitions, vertex_x)


def zone_of(x):
    zb = TL.zb
    z = 0
    for i in range(1, 6):
        if x >= zb[i]:
            z = i
    return min(z, 4)


def terrain_y(x):
    z = zone_of(x)
    u = x - TL.zb[z]
    y = float(BASE)
    if z == 3:
        if 200 <= u < 290:
            y = BASE - 10 * (int((u - 200) // 18) + 1)
        elif 290 <= u < 520:
            y = BASE - 50
        elif 520 <= u < 610:
            y = BASE - 50 + 10 * (int((u - 520) // 18) + 1)
    elif z == 4 and 350 <= u <= 1550:
        y = BASE + 38 * math.sin(math.pi * (u - 350) / 1200)
    for (x0, x1, top) in WORLD[0]:
        if x0 <= x <= x1:
            y = top
        elif x0 - 10 < x < x0:
            f = smoothstep((x - (x0 - 10)) / 10)
            y = y + (top - y) * f
        elif x1 < x < x1 + 10:
            f = smoothstep((x - x1) / 10)
            y = top + (y - top) * f
    if z == 2 and 690 <= u <= 716:  # hop bump to bonk the ? block
        y -= 26 * math.sin(math.pi * (u - 690) / 26)
    return y


def in_transition(x):
    return any(a <= x <= b for (a, b) in WORLD[3])


def pixo_state(t):
    """(world_x, bottom_y, airborne, squash) for the side-view run."""
    x = TL.x_at(t)
    gap = WORLD[1]
    air = False
    if gap[0] <= x <= gap[1]:
        u = (x - gap[0]) / (gap[1] - gap[0])
        y = BASE - 36 * math.sin(math.pi * u)
        air = True
    else:
        y = terrain_y(x)
        air = in_transition(x)
    squash = 1.0
    if air:
        squash = 1.06
    else:  # just landed from the last transition?
        ends = [b for (a, b) in WORLD[3] if b <= x]
        if ends:
            age = TL.t_at_x(x) - TL.t_at_x(max(ends))
            if 0 <= age < 0.18:
                squash = 0.85 + 0.15 * (age / 0.18)
    return x, y, air, squash


# ------------------------------------------------------------------ low-res drawing
_STARS = [( __import__("random").Random(1000 + i).randint(0, LW - 1),
            __import__("random").Random(2000 + i).randint(4, 150),
            __import__("random").Random(3000 + i).choice([1, 1, 2]), i % 3) for i in range(80)]
_CLOUDS = [(__import__("random").Random(4000 + i).randint(0, 260),
             __import__("random").Random(5000 + i).randint(14, 72),
             __import__("random").Random(6000 + i).randint(14, 26)) for i in range(6)]


def draw_backdrop(ld, t, scroll):
    bands = 10
    for i in range(bands):
        f = i / (bands - 1)
        c = tuple(int(PAL["night"][k] + (PAL["sky3"][k] - PAL["night"][k]) * f * 0.55) for k in range(3))
        ld.rectangle([0, int(LH * i / bands), LW, int(LH * (i + 1) / bands) + 1], fill=c)
    for y in range(8, 190, 8):
        off = (y // 8) % 2 * 4
        for x in range(off, LW, 8):
            if (x * 3 + y * 7) % 11 == 0:
                ld.point((x, y), fill=(150, 160, 210))
    fr = int(t * 24) // 9
    for (x, y, s, ph) in _STARS:
        if (fr + ph) % 3:
            ld.rectangle([x, y, x + s - 1, y + s - 1], fill=PAL["cream"])
    mx = int(152 - 8 * math.sin(scroll * 0.002))
    my, r = 36, 13
    pts = [(mx + r * math.cos(a), my + r * math.sin(a)) for a in [i * math.pi / 8 for i in range(16)]]
    ld.polygon(pts, fill=PAL["cream"])
    ld.polygon([(mx, my - r), (mx + r * 0.35, my), (mx, my + r)], fill=(232, 214, 170))
    for (wx, cy, cw) in _CLOUDS:
        x = int((wx - scroll * 0.22) % (LW + 60)) - 30
        ld.rectangle([x, cy, x + cw, cy + 5], fill=(96, 106, 168))
        ld.rectangle([x + 4, cy - 4, x + cw - 6, cy + 1], fill=(120, 130, 192))
        ld.rectangle([x, cy + 4, x + cw, cy + 6], fill=(74, 84, 138))
    # far peaks + hills (parallax)
    for base_y, period, h1, h2, sc, cm, cf in [(206, 64, 56, 36, 0.16, PAL["rock3"], PAL["rock2"]),
                                               (224, 96, 26, 16, 0.42, PAL["hill2"], PAL["hill1"])]:
        off = int(sc * scroll) % period
        x = -off - period
        i = 0
        while x < LW + period:
            h = h1 if i % 2 == 0 else h2
            peak = (x + period // 2, base_y - h)
            ld.polygon([(x, base_y), (x + period, base_y), peak], fill=cm)
            ld.polygon([peak, (x + period, base_y), (x + period * 3 // 4, base_y - h * 0.35)], fill=cf)
            x += period
            i += 1


def draw_flat_ground(ld, gy, scroll):
    ld.rectangle([0, gy, LW, gy + 5], fill=PAL["grass"])
    ld.rectangle([0, gy + 5, LW, LH], fill=PAL["dirt"])
    for x in range(-12, LW + 12, 12):
        sx = x - int(scroll) % 12
        ld.rectangle([sx, gy, sx + 5, gy + 4], fill=PAL["grass_sh"])
        ld.rectangle([sx + 3, gy + 12, sx + 8, gy + 15], fill=PAL["dirt_sh"])


def _board(ld, sx, gy, label, wide=False):
    w = 34 if wide else 24
    ld.rectangle([sx - 1, gy - 24, sx + 1, gy], fill=PAL["brown"])
    ld.rectangle([sx - w // 2 - 2, gy - 42, sx + w // 2 + 2, gy - 24], fill=PAL["brown_sh"])
    ld.rectangle([sx - w // 2, gy - 40, sx + w // 2, gy - 26], fill=PAL["cream"])
    ld.text((sx, gy - 33), label, font=font(11 if not wide else 8, mono=True), fill=PAL["night"], anchor="mm")


def draw_level(ld, t):
    px, _py, air, squash = pixo_state(t)
    scroll = px - SCREEN_PX
    draw_backdrop(ld, t, scroll)
    gap = WORLD[1]
    # terrain surface (sampled), split at the chasm
    x_start = int(math.floor(scroll / 4) * 4) - 8
    spans, cur = [], []
    wx = x_start
    while wx <= scroll + LW + 8:
        if gap[0] <= wx <= gap[1]:
            if len(cur) > 1:
                spans.append(cur)
            cur = []
        else:
            cur.append((wx - scroll, terrain_y(wx)))
        wx += 4
    if len(cur) > 1:
        spans.append(cur)
    for span in spans:
        ld.polygon(span + [(span[-1][0], LH), (span[0][0], LH)], fill=PAL["dirt"])
        band = span + [(x, y + 5) for (x, y) in reversed(span)]
        ld.polygon(band, fill=PAL["grass"])
        for (sx, sy) in span[::3]:
            ld.rectangle([sx, sy, sx + 4, sy + 3], fill=PAL["grass_sh"])
        for (sx, sy) in span[::4]:
            ld.rectangle([sx + 3, sy + 13, sx + 8, sy + 16], fill=PAL["dirt_sh"])
    # chasm pit + shards + lips
    gx0, gx1 = gap[0] - scroll, gap[1] - scroll
    if gx1 > -10 and gx0 < LW + 10:
        ld.rectangle([gx0, BASE, gx1, LH], fill=PAL["night"])
        ld.rectangle([gx0, BASE, gx0 + 2, LH], fill=PAL["rock3"])
        ld.rectangle([gx1 - 2, BASE, gx1, LH], fill=PAL["rock3"])
        for i, fx in enumerate((0.2, 0.45, 0.7, 0.88)):
            bx = gx0 + (gx1 - gx0) * fx
            ld.polygon([(bx - 2, LH - 2), (bx, LH - 9 - (i % 3) * 3), (bx + 2, LH - 2)], fill=PAL["crystal_sh"])
        ld.rectangle([gx0 - 3, BASE, gx0 + 2, BASE + 4], fill=PAL["grass"])
        ld.rectangle([gx1 - 2, BASE, gx1 + 3, BASE + 4], fill=PAL["grass"])
    # decorative scatter (bushes / flowers / rocks) by deterministic hash
    wx = x_start
    while wx <= scroll + LW + 8:
        sx = wx - scroll
        if not (gap[0] <= wx <= gap[1]):
            r = ((int(wx) * 2654435761) >> 8) % 100
            gy = terrain_y(wx)
            if r < 10:
                ld.polygon([(sx - 6, gy), (sx, gy - 8), (sx + 6, gy)], fill=PAL["grass_sh"])
                ld.polygon([(sx - 3, gy), (sx + 1, gy - 6), (sx + 5, gy)], fill=PAL["grass"])
            elif r < 15:
                col = [PAL["cap"], PAL["gold"], PAL["pink"]][int(wx) % 3]
                ld.rectangle([sx, gy - 6, sx + 1, gy], fill=PAL["grass_sh"])
                ld.rectangle([sx - 2, gy - 9, sx + 3, gy - 5], fill=col)
            elif r < 19:
                ld.polygon([(sx - 4, gy), (sx, gy - 5), (sx + 4, gy)], fill=PAL["rock2"])
        wx += 23
    # boards + flags
    zb = TL.zb
    for bx, label, wide in [(zb[0] + 36, "START", True), (zb[1] + 40, "1", False),
                            (zb[2] + 40, "2", False), (zb[3] + 40, "3", False), (zb[4] + 40, "4", False)]:
        sx = bx - scroll
        if -30 < sx < LW + 30:
            _board(ld, sx, terrain_y(bx), label, wide)
    for fx, label, col in [(zb[3] + 330, "\u2212", PAL["cap"]), (zb[3] + 470, "+", PAL["grass"])]:
        sx, gy = fx - scroll, terrain_y(fx)
        if -30 < sx < LW + 30:
            ld.rectangle([sx - 1, gy - 34, sx + 1, gy], fill=PAL["brown"])
            ld.polygon([(sx, gy - 34), (sx + 17, gy - 29), (sx, gy - 24)], fill=col)
            ld.text((sx + 5, gy - 29), label, font=font(11, mono=True), fill=PAL["white"], anchor="mm")
    # ? block (bonked during the hop in zone 2)
    qbx = zb[2] + 709
    qhit = TL.t_at_x(qbx)
    qoff = -6 * math.sin(math.pi * clamp((t - qhit) / 0.35)) if 0 <= t - qhit < 0.35 else 0
    qx = qbx - scroll
    if -30 < qx < LW + 30:
        ld.rectangle([qx - 10, 72 + qoff, qx + 10, 90 + qoff], fill=PAL["gold"])
        ld.rectangle([qx - 10, 72 + qoff, qx + 10, 76 + qoff], fill=PAL["gold_sh"])
        ld.text((qx, 82 + qoff), "?", font=font(13, mono=True), fill=PAL["brown_sh"], anchor="mm")
        if 0 <= t - qhit < 0.4:  # coin pops out
            cy = 72 + qoff - 26 * math.sin(math.pi * clamp((t - qhit) / 0.4))
            pixo.draw_coin(ld, qx, cy, 5, math.cos(t * 18))
    # coins
    for i, (cx, cy) in enumerate(WORLD[2]):
        sx = cx - scroll
        if -12 < sx < LW + 12 and t < TL.t_at_x(cx):
            pixo.draw_coin(ld, sx, cy, 5, math.cos(t * 7 + i * 1.3))
            if abs(t - TL.t_at_x(cx)) < 0.12:
                pixo.draw_sparkle(ld, sx, cy, 8)
    # PIXO (side view, running)
    py = _py
    if not air and not (gap[0] <= px <= gap[1]):
        ld.ellipse([SCREEN_PX - 20, py - 1, SCREEN_PX + 20, py + 5], fill=(24, 30, 58))
    if air:
        legs, wave_i, lean = "jump", 1, 1.6
        eyes, mouth = "happy", "open"
    else:
        phase = int(px // 14) % 4
        legs, wave_i = f"run{phase}", phase % 2
        slope = (terrain_y(px + 10) - terrain_y(px - 10)) / 20
        lean = max(0.4, min(2.2, 1.45 - slope * 1.1))
        eyes = "open" if blink_open(t) else "blink"
        mouth = "grin"
    pixo.draw_pixo_side(ld, SCREEN_PX, py, CHAR_U, {
        "legs": legs, "lean": lean, "cape_wave": wave_i, "scarf_wave": wave_i,
        "eyes": eyes, "mouth": mouth, "squash": squash})
    # running dust at footsteps (every 63 world px)
    if not air:
        step0 = int(px // 63) * 63
        for k in range(3):
            swx = step0 - k * 63
            age = TL.t_at_x(px) - TL.t_at_x(swx)
            if 0 <= age < 0.45 and not (gap[0] <= swx <= gap[1]):
                sx = swx - scroll - age * 14
                sy = terrain_y(swx) + 1 - age * 7
                s = max(1, 3 - int(age * 6))
                ld.rectangle([sx - s, sy - s, sx + s, sy], fill=(196, 178, 140))


def draw_title(ld, t):
    draw_backdrop(ld, t, 0)
    draw_flat_ground(ld, 252, 0)
    p = pop(t, 0.75)
    u = 3.9 * max(0.05, p)
    eyes = "happy" if t > 1.1 else ("open" if blink_open(t) else "blink")
    arms = "wave" if t > 1.0 else "down"
    pixo.draw_pixo_front(ld, 90, 254, u, {
        "eyes": eyes, "mouth": "open" if t > 1.1 else "smile", "arms": arms,
        "squash": 1 + 0.04 * math.sin(t * 7) * (1 if t > 1 else 0)})


def draw_finale(ld, t):
    draw_backdrop(ld, t, 500)
    cxr, cyr = 136, 196
    for i in range(12):
        a0 = math.radians(t * 16 + i * 30)
        a1 = a0 + math.radians(10)
        col = PAL["coin"] if i % 2 else PAL["coin_sh"]
        ld.polygon([(cxr, cyr), (cxr + 60 * math.cos(a0), cyr + 60 * math.sin(a0)),
                    (cxr + 60 * math.cos(a1), cyr + 60 * math.sin(a1))], fill=col)
    draw_flat_ground(ld, 228, 500)
    ld.polygon([(108, 228), (164, 228), (154, 219), (118, 219)], fill=PAL["rock2"])
    pixo.draw_crystal(ld, cxr, cyr, 36, 68)
    if int(t * 4) % 2 == 0:
        pixo.draw_sparkle(ld, cxr - 22, cyr - 32, 6)
        pixo.draw_sparkle(ld, cxr + 24, cyr + 8, 5)
    bounce = abs(math.sin(t * 7))
    pixo.draw_pixo_front(ld, 56, 230 - bounce * 3, 3.5, {
        "eyes": "happy", "mouth": "grin", "arms": "cheer", "legs": "cheer",
        "squash": 1.0 + 0.06 * bounce, "cape": 0.5 * math.sin(t * 5), "scarf": 0.5 * math.cos(t * 6)})
    cols = [PAL["cap"], PAL["gold"], PAL["crystal"], PAL["grass"], PAL["cape_lt"], PAL["pink"]]
    for i in range(26):
        fx = (i * 53) % (LW + 10) - 5
        fy = int((t * (26 + (i % 5) * 5) + i * 61) % (LH + 16)) - 8
        wob = int(3 * math.sin(t * 3 + i * 1.3))
        ld.rectangle([fx + wob, fy, fx + wob + 3, fy + 5], fill=cols[i % len(cols)])


def draw_end(ld, t):
    draw_backdrop(ld, t, 120)
    draw_flat_ground(ld, 248, 120)
    e0 = "open" if blink_open(t, 3.3, 0.4) else "blink"
    pixo.draw_pixo_front(ld, 44, 250, 2.5, {"eyes": e0, "mouth": "smile", "squash": 1 + 0.02 * math.sin(t * 3)})
    pixo.draw_pixo_front(ld, 90, 250, 2.5, {"eyes": "happy", "mouth": "open", "arms": "wave"})
    pixo.draw_pixo_front(ld, 136, 250, 2.5, {"eyes": "open", "mouth": "grin", "arms": "sword", "sword_angle": -16})
    for (x, y, r) in [(24, 150, 4), (160, 130, 3), (90, 110, 3)]:
        if int(t * 2 + x) % 3:
            pixo.draw_sparkle(ld, x, y, r)


# ------------------------------------------------------------------ final-res overlays
def panel(fd, x, y, w, h, fill=PAL["night"], border=PAL["gold"], bw=5):
    fd.rectangle([x, y, x + w, y + h], fill=border)
    fd.rectangle([x + bw, y + bw, x + w - bw, y + h - bw], fill=fill)
    for cx, cy in ((x, y), (x + w - 12, y), (x, y + h - 12), (x + w - 12, y + h - 12)):
        fd.rectangle([cx, cy, cx + 12, cy + 12], fill=border)


def chip(fd, y, text, fnt, border=PAL["gold"]):
    w = int(fd.textlength(text, font=fnt)) + 56
    panel(fd, (W - w) // 2, y, w, 62, fill=PAL["night"], border=border, bw=4)
    fd.text((W // 2, y + 31), text, font=fnt, fill=PAL["cream"], anchor="mm")
    return w


def chip_left(fd, x, y, text, fnt, border=PAL["gold"], scale=1.0):
    w = int((fd.textlength(text, font=fnt) + 52) * max(0.05, min(1.0, scale)))
    panel(fd, x, y, w, 58, fill=PAL["night"], border=border, bw=4)
    if scale > 0.55:
        fd.text((x + w // 2, y + 29), text, font=fnt, fill=PAL["cream"], anchor="mm")
    return w


def _merge_ops(raw):
    """Attach standalone operators to their neighbours ('-4x', 'f(x)=', ...)."""
    out, prefix = [], ""
    for w in raw:
        if w in ("\u2212", "-", "+"):
            prefix += w
            continue
        if out and w in ("=", "\u2192", "<", ">"):
            out[-1] += w
            continue
        out.append(prefix + w)
        prefix = ""
    if prefix and out:
        out[-1] += prefix
    return out


def _chunks(text):
    words, chunks, cur = _merge_ops(text.split()), [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 8:
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        chunks.append(" ".join(cur))
    return chunks


CAPTION_CHUNKS = [_chunks(t) for t in DISPLAY]


def draw_captions(fd, t):
    ci = TL.clip_at(t)
    if ci is None:
        return
    s, e = TL.starts[ci], TL.ends[ci]
    chunks = CAPTION_CHUNKS[ci]
    weights = [len(c) + 1 for c in chunks]
    total_w = sum(weights)
    pos = clamp((t - s) / max(0.01, e - s)) * total_w
    idx, acc = 0, 0.0
    for i, wgt in enumerate(weights):
        if acc + wgt > pos or i == len(chunks) - 1:
            idx, acc = i, acc
            break
        acc += wgt
    chunk = chunks[idx]
    cprog = clamp((pos - acc) / weights[idx]) if weights[idx] else 1.0
    words = chunk.split()
    fnt = font(35)
    # greedy wrap to <= 640px
    lines, cur, curw = [], [], 0.0
    space_w = fd.textlength(" ", font=fnt)
    for w in words:
        ww = fd.textlength(w, font=fnt)
        if cur and curw + space_w + ww > 640:
            lines.append(cur)
            cur, curw = [w], ww
        else:
            cur.append(w)
            curw += ww + (space_w if cur[:-1] else 0)
    if cur:
        lines.append(cur)
    lines = lines[:2]
    ph = 34 + len(lines) * 46 + 12
    y0 = 1224 - ph
    fd.rectangle([22, y0, W - 22, 1224], fill=PAL["gold"])
    fd.rectangle([27, y0 + 5, W - 27, 1219], fill=(12, 14, 34))
    active_word = min(len(words) - 1, int(cprog * len(words)))
    wi = 0
    for li, line in enumerate(lines):
        total_line_w = sum(fd.textlength(w, font=fnt) for w in line) + space_w * (len(line) - 1)
        x = (W - total_line_w) / 2
        y = y0 + 34 + li * 46
        for w in line:
            ww = fd.textlength(w, font=fnt)
            if wi == active_word:
                fd.rectangle([x - 7, y - 25, x + ww + 7, y + 15], fill=PAL["gold"])
                fd.text((x, y), w, font=fnt, fill=PAL["night"], anchor="lm")
            else:
                fd.text((x, y), w, font=fnt, fill=PAL["cream"], anchor="lm")
            x += ww + space_w
            wi += 1


def overlay_title(fd, t):
    a = pop(t - 0.2, 0.7)
    if a > 0:
        fd.text((W // 2, 148), "PIXO", font=font(int(100 * a) + 1), fill=PAL["gold"], anchor="mm",
                stroke_width=10, stroke_fill=PAL["night"])
    if t > 0.8:
        a2 = pop(t - 0.8, 0.6)
        if a2 > 0.5:
            chip(fd, 222, "LEVEL 1 \u00b7 VARIATIONS", font(32, True), PAL["crystal"])
    if t > 2.2 and int(t * 1.6) % 2 == 0:
        fd.text((W // 2, 330), "PRESS START", font=font(27, mono=True), fill=PAL["cream"], anchor="mm",
                stroke_width=6, stroke_fill=PAL["night"])


def overlay_level(fd, t):
    ci = TL.clip_at(t)
    # step chip (left-anchored so it never collides with the coin HUD)
    if ci is not None and ci >= 1 and STEP_CHIPS[ci]:
        a = pop(t - TL.starts[ci], 0.45)
        if a > 0.04:
            chip_left(fd, 24, 28, STEP_CHIPS[ci], font(25, mono=True), PAL["gold"], a)
    elif ci == 0 and t >= LEVEL_T0:
        chip_left(fd, 24, 28, "WORLD 1 \u00b7 VARIATIONS", font(25, mono=True), PAL["crystal"])
    # coin HUD
    got = sum(1 for (cx, _cy) in WORLD[2] if TL.t_at_x(cx) < t)
    panel(fd, W - 190, 24, 166, 58, fill=PAL["night"], border=PAL["gold"], bw=4)
    fd.ellipse([W - 172, 37, W - 140, 69], fill=PAL["coin"], outline=PAL["coin_sh"], width=4)
    fd.text((W - 100, 53), f"x {got:02d}", font=font(34, mono=True), fill=PAL["cream"], anchor="mm")
    # parabola vertex label
    if ci == 4 and WORLD[4] - 280 <= TL.x_at(t) <= WORLD[4] + 90:
        vx = WORLD[4]
        sx = max(110, min(W - 110, (vx - TL.x_at(t) + SCREEN_PX) * SCALE))
        if True:
            panel(fd, int(sx) - 78, 916, 156, 48, fill=PAL["night"], border=PAL["crystal"], bw=4)
            fd.text((sx, 940), "MIN \u22121", font=font(27, mono=True), fill=PAL["cream"], anchor="mm")


def overlay_finale(fd, t):
    lt = t - TL.finale_start
    if lt > 0.35:
        a = pop(lt - 0.35, 0.65)
        if a > 0:
            fd.text((W // 2, 300), "LEVEL UP!", font=font(int(90 * a) + 1), fill=PAL["gold"], anchor="mm",
                    stroke_width=11, stroke_fill=PAL["night"])
    if lt > 1.0:
        a2 = pop(lt - 1.0, 0.55)
        if a2 > 0.5:
            chip(fd, 388, "GAME SAVED!", font(34, mono=True), PAL["grass"])


def overlay_end(fd, t):
    fd.text((W // 2, 170), "PIXO", font=font(96), fill=PAL["gold"], anchor="mm",
            stroke_width=10, stroke_fill=PAL["night"])
    fd.text((W // 2, 252), "LEVEL 2 \u00b7 COMING SOON", font=font(31, mono=True), fill=PAL["cream"], anchor="mm")
    chip(fd, 1148, "DRAWN & ANIMATED WITH CODE", font(28, mono=True), PAL["crystal"])


# ------------------------------------------------------------------ sound events
def build_events(tl):
    events = []
    for (cx, _cy) in WORLD[2]:
        if TL.zb[0] - 5 < cx < TL.zb[5]:
            events.append((tl.t_at_x(cx), "coin"))
    gap = WORLD[1]
    events.append((tl.t_at_x(gap[0]), "jump"))
    events.append((tl.t_at_x(gap[1]) + 0.05, "land"))
    qhit = tl.t_at_x(tl.zb[2] + 709)
    events.append((qhit, "bump"))
    events.append((qhit + 0.08, "coin"))
    for (x0, x1, _top) in WORLD[0]:
        events.append((tl.t_at_x(x0 - 10), "jump"))
        events.append((tl.t_at_x(x0 + 10), "land"))
        events.append((tl.t_at_x(x1 + 10), "land"))
    for k in range(1, 10):
        bx = tl.zb[3] + 200 + k * 18 if k <= 5 else tl.zb[3] + 520 + (k - 5) * 18
        events.append((tl.t_at_x(bx) + 0.03, "land"))
    for i in range(1, 5):
        events.append((tl.starts[i] + 0.02, "checkpoint"))
    events.append((tl.starts[5] + 0.02, "powerup"))
    events.append((tl.starts[5] + 0.55, "ding"))
    events.sort()
    return events


# ------------------------------------------------------------------ frame / main
_SCAN = None


def render_frame(t):
    global _SCAN
    low = Image.new("RGB", (LW, LH), PAL["night"])
    ld = ImageDraw.Draw(low)
    if t < LEVEL_T0:
        draw_title(ld, t)
    elif t < TL.finale_start:
        draw_level(ld, t)
    elif t < TL.ends[5]:
        draw_finale(ld, t)
    else:
        draw_end(ld, t)
    img = low.resize((W, H), Image.NEAREST)
    if _SCAN is None:
        _SCAN = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(_SCAN)
        for y in range(0, H, 4):
            od.line([(0, y), (W, y)], fill=(10, 10, 30, 26))
    img = Image.alpha_composite(img.convert("RGBA"), _SCAN).convert("RGB")
    fd = ImageDraw.Draw(img)
    if t < LEVEL_T0:
        overlay_title(fd, t)
    elif t < TL.finale_start:
        overlay_level(fd, t)
    elif t < TL.ends[5]:
        overlay_finale(fd, t)
    else:
        overlay_end(fd, t)
    if t < TL.ends[5]:
        draw_captions(fd, t)
    return img


def build_timeline():
    global TL, WORLD
    TL = Timeline()
    WORLD = build_world(TL)
    return TL


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    args = ap.parse_args()
    tl = build_timeline()
    print(f"clips: {[round(d,1) for d in tl.durs]} total={tl.total:.1f}s zones={[round(z) for z in tl.zb]}")

    if args.preview:
        prev = OUT / "preview2"
        prev.mkdir(parents=True, exist_ok=True)
        gap_t = tl.t_at_x(WORLD[1][0]) + 0.35
        vtx_t = tl.t_at_x(WORLD[4]) + 0.6
        for t in [1.8, 7.5, tl.starts[1] + 5, gap_t, tl.starts[3] + 4.5, vtx_t, tl.starts[5] + 2.5, tl.total - 1.4]:
            p = prev / f"frame_{t:06.2f}s.png"
            render_frame(t).save(p)
            print("preview", p.name)
        return

    OUT.mkdir(parents=True, exist_ok=True)
    silent = OUT / "_pixo_level_silent.mp4"
    mix_path = HERE / "audio" / "mix.wav"
    n = int(tl.total * FPS)
    writer = imageio_ffmpeg.write_frames(
        str(silent), (W, H), fps=FPS, codec="libx264", pix_fmt_in="rgb24",
        output_params=["-crf", "17", "-movflags", "+faststart"])
    writer.send(None)
    try:
        for i in range(n):
            writer.send(render_frame(i / FPS).tobytes())
            if i % 96 == 0:
                print(f"frame {i}/{n}")
    finally:
        writer.close()
    print("silent video done, mixing soundtrack...")
    clips = [(tl.starts[i], VO_DIR / f"line{i}.mp3") for i in range(6)]
    ducks = [(tl.starts[i] - 0.05, tl.ends[i] + 0.15) for i in range(6)]
    soundtrack.render_mix(tl.total, clips, ducks, build_events(tl), mix_path)
    final = OUT / "pixo-level1-variations.mp4"
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([exe, "-y", "-v", "error", "-i", str(silent), "-i", str(mix_path),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", str(final)], check=True)
    silent.unlink(missing_ok=True)
    print("wrote", final)


if __name__ == "__main__":
    main()
