#!/usr/bin/env python3
"""Render PIXO character sheet + pose sheet (uses pixo.py renderer)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import pixo
from pixo import PAL, draw_pixo_front, draw_pixo_side

OUT = Path(__file__).parent / "output"
OUT.mkdir(exist_ok=True)
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

def font(sz, mono=False):
    return ImageFont.truetype(MONO if mono else BOLD, sz)

def bg(w, h, top=PAL["night"], bot=PAL["sky2"]):
    img = Image.new("RGB", (w, h), top)
    d = ImageDraw.Draw(img)
    # flat dithered sky bands (8-bit gradient substitute)
    bands = 14
    for i in range(bands):
        y0 = int(h * i / bands)
        f = i / max(1, bands - 1)
        c = tuple(int(top[k] + (bot[k] - top[k]) * f) for k in range(3))
        d.rectangle([0, y0, w, int(h * (i + 1) / bands) + 1], fill=c)
    # dither checker sparse
    for y in range(0, h, 16):
        for x in range((y // 16) % 2 * 8, w, 16):
            if (x * 7 + y * 13) % 5 == 0:
                d.point((x, y), fill=(255, 255, 255))
    return img

def ground(d, y, w, col=PAL["grass"], dirt=PAL["dirt"]):
    d.rectangle([0, y, w, y + 14], fill=col)
    d.rectangle([0, y + 14, w, y + 400], fill=dirt)
    for x in range(0, w, 28):
        d.rectangle([x, y, x + 10, y + 6], fill=PAL["grass_sh"])
        d.rectangle([x + 8, y + 24, x + 16, y + 30], fill=PAL["dirt_sh"])

# ------------------------------------------------------------------ character sheet
def character_sheet():
    W, H = 1600, 980
    img = bg(W, H)
    d = ImageDraw.Draw(img)
    d.text((W//2, 52), "PIXO  —  CHARACTER SHEET", font=font(52), fill=PAL["cream"], anchor="mm")
    d.text((W//2, 102), "8-BIT x LOW-POLY  •  front + side views  •  drawn 100% with code", font=font(26, mono=True), fill=PAL["gold"], anchor="mm")
    # faceted moon + low-poly mountain backdrop
    import math as _m
    moon = [(1130 + 95 * _m.cos(a), 300 + 95 * _m.sin(a)) for a in [i * _m.pi / 8 for i in range(16)]]
    d.polygon(moon, fill=PAL["cream"])
    d.polygon([(1130, 205), (1158, 300), (1130, 395), (1130, 300)], fill=(232, 214, 170))
    peaks = [(0, 620), (180, 400), (330, 540), (520, 360), (700, 560), (900, 430),
             (1080, 580), (1260, 420), (1420, 560), (1600, 470), (1600, 980), (0, 980)]
    d.polygon(peaks, fill=PAL["rock3"])
    peaks2 = [(0, 760), (260, 560), (470, 710), (760, 540), (1020, 730), (1280, 570), (1600, 720), (1600, 980), (0, 980)]
    d.polygon(peaks2, fill=PAL["hill2"])
    # (clean bare peaks — snow caps read as floating hats at this scale)
    ground(d, H - 130, W)
    u = 13
    # front hero (sword raised)
    draw_pixo_front(d, 330, H - 130, u, {"eyes": "open", "mouth": "grin", "arms": "sword",
                                         "sword_angle": -18, "cape": 0.4, "scarf": 0.4})
    d.text((330, H - 96), "FRONT", font=font(28, mono=True), fill=PAL["cream"], anchor="mm")
    # front wave
    draw_pixo_front(d, 800, H - 130, u, {"eyes": "happy", "mouth": "open", "arms": "wave", "cape": -0.3, "scarf": -0.3})
    d.text((800, H - 96), "FRONT · WAVE", font=font(28, mono=True), fill=PAL["cream"], anchor="mm")
    # side run
    draw_pixo_side(d, 1250, H - 130, u, {"legs": "run0", "lean": 1.8, "cape_wave": 1, "scarf_wave": 1, "mouth": "grin"})
    d.text((1250, H - 96), "SIDE · RUN", font=font(28, mono=True), fill=PAL["cream"], anchor="mm")
    # stars decoration
    for (x, y, r) in [(120, 200, 16), (700, 170, 12), (1450, 240, 18), (1020, 300, 10)]:
        pixo.draw_sparkle(d, x, y, r)
    img.save(OUT / "pixo-character-sheet.png")
    print("character sheet ->", OUT / "pixo-character-sheet.png")

# ------------------------------------------------------------------ pose sheet
FRONT_POSES = [
    ("01 IDLE",       {"eyes": "open", "mouth": "smile", "arms": "down", "legs": "stand"}),
    ("02 WAVE",       {"eyes": "happy", "mouth": "open", "arms": "wave"}),
    ("03 THINK",      {"eyes": "open", "look": (0.5, -0.4), "mouth": "flat", "arms": "think", "brows": "raised"}),
    ("04 POINT",      {"eyes": "open", "look": (0.7, 0), "mouth": "grin", "arms": "point"}),
    ("05 PRESENT",    {"eyes": "happy", "mouth": "grin", "arms": "present"}),
    ("06 CELEBRATE",  {"eyes": "happy", "mouth": "grin", "arms": "cheer", "legs": "cheer", "squash": 1.06}),
    ("07 SWORD",      {"eyes": "open", "mouth": "grin", "arms": "sword", "sword_angle": -25}),
    ("08 SLASH",      {"eyes": "open", "mouth": "open", "arms": "sword", "sword_angle": 62, "squash": 0.94}),
    ("09 JOG (front)",{"eyes": "open", "mouth": "smile", "arms": "jog_a", "legs": "jog_a", "squash": 0.97}),
    ("10 LAND",       {"eyes": "open", "mouth": "wow", "arms": "down", "legs": "land", "squash": 0.84}),
    ("11 TIRED",      {"eyes": "sleep", "mouth": "sleep", "arms": "tired", "brows": "flat", "squash": 0.96}),
    ("12 DIZZY",      {"eyes": "dizzy", "mouth": "sad", "arms": "down", "brows": "sad", "squash": 0.95}),
]
SIDE_POSES = [
    ("13 RUN A", {"legs": "run0", "lean": 1.8, "cape_wave": 1, "scarf_wave": 1, "mouth": "grin"}),
    ("14 RUN B", {"legs": "run1", "lean": 1.4, "cape_wave": 0, "scarf_wave": 0, "mouth": "smile"}),
    ("15 RUN C", {"legs": "run2", "lean": 1.8, "cape_wave": 1, "scarf_wave": 1, "mouth": "grin"}),
    ("16 RUN D", {"legs": "run3", "lean": 1.4, "cape_wave": 0, "scarf_wave": 0, "mouth": "smile"}),
    ("17 JUMP",  {"legs": "jump", "lean": 0.8, "cape_wave": 1, "scarf_wave": 1, "mouth": "open", "eyes": "happy"}),
    ("18 LAND",  {"legs": "land", "lean": 0.4, "cape_wave": 0, "squash": 0.88, "mouth": "wow"}),
    ("19 SPRINT SWORD", {"legs": "run0", "lean": 1.8, "cape_wave": 1, "arm": "sword", "sword_back": False, "mouth": "grin"}),
    ("20 WALK / POINT", {"legs": "point", "lean": 0.3, "arm": "point", "cape_wave": 0}),
]

def pose_sheet():
    cols, cell_w, cell_h = 4, 400, 430
    rows = 5
    W, H = cols * cell_w, rows * cell_h + 90
    img = bg(W, H)
    d = ImageDraw.Draw(img)
    d.text((W//2, 44), "PIXO  —  POSE SHEET", font=font(52), fill=PAL["cream"], anchor="mm")
    u = 8.2
    all_items = [(name, pose, "front") for name, pose in FRONT_POSES] + \
                [(name, pose, "side") for name, pose in SIDE_POSES]
    for i, (name, pose, view) in enumerate(all_items):
        r, c = divmod(i, cols)
        x0, y0 = c * cell_w, 90 + r * cell_h
        # cell panel
        d.rounded_rectangle([x0 + 14, y0 + 10, x0 + cell_w - 14, y0 + cell_h - 12],
                            radius=18, fill=(32, 40, 84), outline=PAL["gold"], width=3)
        gy = y0 + cell_h - 66
        d.rectangle([x0 + 30, gy, x0 + cell_w - 30, gy + 10], fill=PAL["grass"])
        d.rectangle([x0 + 30, gy + 10, x0 + cell_w - 30, gy + 26], fill=PAL["dirt"])
        cx = x0 + cell_w // 2
        if view == "front":
            draw_pixo_front(d, cx, gy, u, pose)
        else:
            draw_pixo_side(d, cx, gy, u, pose)
        d.text((x0 + cell_w//2, y0 + cell_h - 40), name, font=font(26, mono=True), fill=PAL["cream"], anchor="mm")
    img.save(OUT / "pixo-pose-sheet.png")
    print("pose sheet ->", OUT / "pixo-pose-sheet.png")

if __name__ == "__main__":
    character_sheet()
    pose_sheet()
