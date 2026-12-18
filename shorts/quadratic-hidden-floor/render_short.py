#!/usr/bin/env python3
"""Render the silent, captioned draft of The Curve Has a Floor.

Requires Pillow and imageio-ffmpeg. The caption timing is an editable estimate;
replace it with word alignment from the final voice recording before publication.
"""
from __future__ import annotations

import math
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
import imageio_ffmpeg

W, H, FPS = 720, 1280, 24
DURATION = 39.0
OUT = Path(__file__).with_name("the-curve-has-a-floor-silent-draft.mp4")

INK = (31, 26, 37)
CHALK = (243, 239, 221)
TEAL = (16, 41, 49)
TEAL_LIGHT = (35, 76, 79)
AMBER = (246, 177, 80)
GOLD = (255, 211, 119)
VIOLET = (51, 39, 84)
CORAL = (218, 103, 99)
WHITE = (255, 255, 255)

FONT_REG_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

def font(size: int, bold: bool = False, mono: bool = False):
    path = FONT_MONO_PATH if mono else FONT_BOLD_PATH if bold else FONT_REG_PATH
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()

NARRATION = (
    "Three numbers hide a floor exactly one step below zero, and this curve refuses to fall through it. "
    "You see, x squared minus four x plus three. On the board, minus four x looks like a trapdoor, "
    "dragging everything down. Our builder removes two strips, each two units wide, from an x by x square. "
    "Their shared corner is four little tiles removed twice. Add those four back. To keep the equation honest, "
    "take four right back. Nothing changed; the balance still holds. Now the pieces snap into one square: "
    "x minus two, squared. The leftover is negative one. A square can never be less than zero. "
    "It reaches zero when x is two. So the whole curve bottoms at negative one, right there. "
    "Three numbers, four corner tiles, one hidden floor. The curve wasn't falling forever. "
    "It was hiding its level ground."
)

# Estimated word-by-word caption timing. Natural punctuation pauses are weighted,
# then the whole estimate is fit to the 39-second silent draft.
TOKENS = re.findall(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)?|[−–-]|[.,;:]", NARRATION)
WORDS = [tok for tok in TOKENS if re.match(r"[A-Za-z0-9]", tok)]

def caption_schedule():
    weights = []
    for i, tok in enumerate(TOKENS):
        if re.match(r"[A-Za-z0-9]", tok):
            syllableish = max(1, min(4, len(re.findall(r"[aeiouy]+", tok.lower()))))
            weights.append(0.82 + 0.10 * syllableish)
        elif tok in ".;:!?":
            weights.append(0.45)
        elif tok == ",":
            weights.append(0.20)
        else:
            weights.append(0.03)
    scale = DURATION / sum(weights)
    out, cursor = [], 0.0
    for tok, weight in zip(TOKENS, weights):
        span = weight * scale
        if re.match(r"[A-Za-z0-9]", tok):
            out.append((cursor, cursor + span, tok))
        cursor += span
    return out

CAPTIONS = caption_schedule()


def rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def make_room():
    # Overscan gives the slow, continuous camera drift a little breathing room.
    cw = W + 48
    im = Image.new("RGB", (cw, H))
    px = im.load()
    for y in range(H):
        u = y / H
        col = (int(12 + 16*u), int(22 + 22*u), int(34 + 24*u))
        for x in range(cw):
            px[x, y] = col
    glow = Image.new("RGBA", (cw, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((cw-265, 58, cw+35, 410), fill=(249, 157, 67, 96))
    gd.ellipse((-170, 370, 215, 800), fill=(76, 107, 162, 48))
    glow = glow.filter(ImageFilter.GaussianBlur(85))
    im = Image.alpha_composite(im.convert("RGBA"), glow)
    d = ImageDraw.Draw(im)

    # Chalkboard, timber frame and subtle horizontal paneling.
    d.rectangle((34, 150, 707, 820), fill=(38, 26, 35, 255))
    d.rounded_rectangle((45, 160, 696, 806), radius=12,
                        fill=TEAL + (255,), outline=(129, 91, 62, 255), width=13)
    d.line((64, 181, 676, 181), fill=(78, 111, 103, 120), width=2)
    d.rectangle((69, 773, 673, 794), fill=(123, 82, 55, 255))
    d.line((91, 813, 652, 813), fill=(255, 202, 133, 65), width=2)

    # Wall boards and a deliberately visible practical lamp.
    for y in (838, 883, 928, 973, 1018, 1063, 1108, 1153, 1198):
        d.line((0, y, cw, y-10), fill=(130, 90, 74, 75), width=3)
    d.line((595, 0, 595, 96), fill=(37, 25, 31, 255), width=5)
    d.ellipse((554, 74, 638, 158), fill=(70, 45, 36, 255), outline=(206, 151, 86, 255), width=5)
    d.ellipse((571, 90, 621, 142), fill=(255, 200, 112, 255))
    d.polygon([(563, 139), (629, 139), (666, 230), (526, 230)], fill=(245, 169, 86, 34))
    d.line((564, 141, 527, 226), fill=(244, 185, 114, 90), width=2)
    d.line((629, 141, 666, 226), fill=(244, 185, 114, 90), width=2)

    # Perspective floor: long boards converge near the bench.
    d.polygon([(0, 840), (cw, 840), (cw, H), (0, H)], fill=(28, 23, 36, 255))
    for x in range(-250, cw+250, 130):
        d.line((360, 840, x, H), fill=(119, 79, 74, 80), width=3)
    for y in (900, 977, 1070, 1182):
        d.line((0, y, cw, y-8), fill=(119, 79, 74, 85), width=3)

    # Low blue-violet contact shadows under table and character.
    d.ellipse((48, 1110, 297, 1192), fill=(35, 24, 62, 150))
    d.ellipse((300, 1090, 685, 1186), fill=(35, 24, 62, 170))
    return im

ROOM = make_room()


def draw_character(im, t, cam):
    d = ImageDraw.Draw(im)
    ox = 98 + cam
    # Legs and planted shoes; no idle bob.
    d.line((ox+50, 1025, ox+38, 1120), fill=(33, 20, 29, 255), width=17)
    d.line((ox+92, 1025, ox+111, 1118), fill=(33, 20, 29, 255), width=17)
    rounded(d, (ox+17, 1110, ox+63, 1133), 10, (19, 18, 28, 255))
    rounded(d, (ox+91, 1110, ox+139, 1133), 10, (19, 18, 28, 255))
    # Apron body with ink outline.
    d.polygon([(ox+30, 859), (ox+112, 859), (ox+137, 1033), (ox+19, 1033)],
              fill=(39, 124, 120, 255), outline=(36, 19, 28, 255))
    d.line((ox+31, 885, ox+112, 885), fill=(243, 190, 108, 255), width=7)
    d.rectangle((ox+49, 933, ox+103, 980), fill=(34, 100, 99, 255), outline=(25, 34, 39, 255), width=3)
    # Arms: purposeful reach toward the tile bench during the tile beat.
    reach = 1 if 10 <= t < 19 else 0
    shoulder = (ox+29, 900)
    elbow = (ox+7, 944) if not reach else (ox+57, 923)
    hand = (ox-1, 993) if not reach else (ox+161, 934)
    d.line((shoulder, elbow, hand), fill=(31, 19, 27, 255), width=13, joint="curve")
    d.ellipse((hand[0]-11, hand[1]-11, hand[0]+11, hand[1]+11), fill=(40, 26, 31, 255))
    d.line((ox+111, 899, ox+139, 950, ox+126, 991), fill=(31, 19, 27, 255), width=13, joint="curve")
    d.ellipse((ox+116, 981, ox+136, 1001), fill=(40, 26, 31, 255))
    # Oversized rounded-egg head, lilac shade, and a tiny work cap.
    d.ellipse((ox+17, 699, ox+139, 858), fill=(252, 249, 244, 255), outline=(36, 19, 28, 255), width=8)
    d.ellipse((ox+20, 766, ox+61, 849), fill=(218, 204, 221, 160))
    d.pieslice((ox+24, 682, ox+136, 766), 180, 360, fill=(222, 144, 63, 255), outline=(36, 19, 28, 255), width=5)
    d.rectangle((ox+19, 724, ox+141, 738), fill=(36, 19, 28, 255))
    # Focused brow, half-lidded eyes, leaf-shaped smirk.
    d.line((ox+47, 773, ox+72, 766), fill=(36, 19, 28, 255), width=5)
    d.line((ox+91, 766, ox+115, 773), fill=(36, 19, 28, 255), width=5)
    d.ellipse((ox+51, 778, ox+69, 794), fill=(36, 19, 28, 255))
    d.ellipse((ox+96, 778, ox+114, 794), fill=(36, 19, 28, 255))
    d.arc((ox+73, 798, ox+109, 830), 18, 150, fill=(117, 48, 50, 255), width=4)
    # Light-colored crescent rim on the lamp side.
    d.arc((ox+20, 701, ox+141, 858), 255, 80, fill=(255, 195, 101, 220), width=5)


def centered(d, xy, text, fnt, fill, stroke_width=0, stroke_fill=None):
    d.text(xy, text, font=fnt, fill=fill, anchor="mm", stroke_width=stroke_width,
           stroke_fill=stroke_fill)


def chalk_text(d, xy, text, size=37, color=CHALK, mono=True):
    centered(d, xy, text, font(size, bold=True, mono=mono), color, 1, (13, 39, 43))


def draw_graph(d, t, vertex=False):
    # Plot y=(x-2)^2-1 in chalk, with a genuine vertex at (2,-1).
    left, right, top, bottom = 138, 648, 380, 699
    xmin, xmax, ymin, ymax = -1.2, 5.2, -2.2, 7.0
    def p(x, y):
        return (left + (x-xmin)/(xmax-xmin)*(right-left),
                bottom - (y-ymin)/(ymax-ymin)*(bottom-top))
    for x in range(-1, 6):
        X = p(x, ymin)[0]
        d.line((X, top, X, bottom), fill=(172, 198, 175, 48), width=1)
    for y in range(-2, 8):
        Y = p(xmin, y)[1]
        d.line((left, Y, right, Y), fill=(172, 198, 175, 48), width=1)
    xaxis = p(xmin, 0)[1]
    yaxis = p(0, ymin)[0]
    d.line((left, xaxis, right, xaxis), fill=(220, 228, 205, 210), width=3)
    d.line((yaxis, top, yaxis, bottom), fill=(220, 228, 205, 210), width=3)
    # Draw the curve progressively through the reveal.
    progress = 1.0 if t < 27.0 else max(0.05, min(1, (t-27.0)/3.8))
    endx = xmin + (xmax-xmin)*progress
    points = []
    n = 110
    for i in range(n+1):
        x = xmin + (endx-xmin)*i/n
        y = (x-2)**2 - 1
        points.append(p(x, y))
    d.line(points, fill=(246, 177, 80, 255), width=8, joint="curve")
    for x in range(-1, 6):
        X = p(x, 0)[0]
        d.line((X, xaxis-5, X, xaxis+5), fill=(245, 239, 221, 220), width=2)
        centered(d, (X, xaxis+24), str(x), font(16, mono=True), CHALK)
    if vertex and t >= 30.2:
        vx, vy = p(2, -1)
        d.ellipse((vx-12, vy-12, vx+12, vy+12), fill=GOLD, outline=(255,255,255,255), width=3)
        d.line((vx, vy, vx+72, vy+53), fill=GOLD, width=3)
        centered(d, (vx+117, vy+67), "(2, −1)", font(24, bold=True, mono=True), GOLD)


def draw_tiles(d, t):
    # Four unit tiles repair the shared 2×2 corner in the area model.
    start_x, start_y, size, gap = 406, 920, 58, 8
    appear = max(0.0, min(1.0, (t-12.0)/5.2))
    count = min(4, int(appear * 4.001))
    for i in range(count):
        row, col = divmod(i, 2)
        x = start_x + col*(size+gap)
        y = start_y + row*(size+gap)
        d.rounded_rectangle((x-8, y+8, x+size+8, y+size+8), radius=10, fill=(32, 22, 46, 220))
        d.rounded_rectangle((x, y, x+size, y+size), radius=8,
                            fill=AMBER, outline=(255, 224, 157, 255), width=3)
        d.line((x+11, y+10, x+size-12, y+10), fill=(255, 244, 215, 200), width=3)
        centered(d, (x+size/2, y+size/2+2), "+1", font(20, bold=True, mono=True), INK)
    if t >= 17.0:
        centered(d, (start_x+65, start_y+143), "+4", font(26, bold=True, mono=True), GOLD)


def draw_scene(t):
    # Slow continuous drift, then a gentle push into the proof and pull back.
    cam_x = int(4 + 28*(t/DURATION) + 4*math.sin(t*.24))
    drift = 0  # all set elements share the same camera crop below
    im = ROOM.copy()
    d = ImageDraw.Draw(im, "RGBA")
    draw_character(im, t, drift)
    d = ImageDraw.Draw(im, "RGBA")

    # Board contents change as physical chalk marks, not floating infographic cards.
    if t < 5.2:
        chalk_text(d, (370+drift, 250), "x² − 4x + 3", 48)
        chalk_text(d, (370+drift, 318), "where is the floor?", 27, (213, 228, 208, 255), mono=False)
        draw_graph(d, 3.4, vertex=False)
        # Trapdoor under the descending side of the curve.
        d.rectangle((238+drift, 714, 361+drift, 763), fill=(90, 44, 48, 255), outline=CORAL+(255,), width=4)
        d.line((240+drift, 715, 356+drift, 760), fill=(219, 110, 97, 255), width=4)
    elif t < 10.2:
        chalk_text(d, (370+drift, 250), "x² − 4x + 3", 48)
        chalk_text(d, (370+drift, 318), "−4x  →  trapdoor", 31, CORAL+(255,), mono=True)
        draw_graph(d, 8.0, vertex=False)
        d.rectangle((238+drift, 714, 361+drift, 763), fill=(90, 44, 48, 255), outline=CORAL+(255,), width=4)
        d.line((240+drift, 715, 356+drift, 760), fill=(219, 110, 97, 255), width=4)
    elif t < 18.0:
        chalk_text(d, (370+drift, 235), "x² − 4x + 3", 42)
        chalk_text(d, (370+drift, 294), "two strips: 2 × x", 29, (220, 235, 215, 255), mono=False)
        # A physical square-area model with two cut strips and a marked shared corner.
        bx, by, side = 346+drift, 385, 220
        d.rectangle((bx, by, bx+side, by+side), fill=(24, 65, 68, 255), outline=CHALK+(255,), width=4)
        d.rectangle((bx, by, bx+69, by+side), fill=(205, 108, 87, 235), outline=(255, 207, 167, 255), width=3)
        d.rectangle((bx, by, bx+side, by+69), fill=(205, 108, 87, 235), outline=(255, 207, 167, 255), width=3)
        d.rectangle((bx, by, bx+69, by+69), fill=AMBER+(255,), outline=(255, 241, 197, 255), width=3)
        centered(d, (bx+34, by+37), "4", font(28, bold=True, mono=True), INK)
        chalk_text(d, (370+drift, 673), "shared corner counted twice", 24, GOLD, mono=False)
        draw_tiles(d, t)
    elif t < 24.0:
        chalk_text(d, (370+drift, 255), "x² − 4x + 3", 45)
        chalk_text(d, (370+drift, 360), "+4       −4", 43, GOLD)
        chalk_text(d, (370+drift, 436), "same equation", 30, (220, 235, 215, 255), mono=False)
        # Balance scale is an in-world prop and settles level.
        d.line((320+drift, 612, 420+drift, 612), fill=GOLD+(255,), width=7)
        d.line((370+drift, 612, 370+drift, 706), fill=CHALK+(240,), width=5)
        d.polygon([(338+drift, 706), (402+drift, 706), (370+drift, 662)], fill=(173, 117, 65, 255))
        d.line((323+drift, 612, 306+drift, 664), fill=CHALK+(220,), width=3)
        d.line((417+drift, 612, 434+drift, 664), fill=CHALK+(220,), width=3)
        d.arc((288+drift, 650, 325+drift, 678), 0, 180, fill=GOLD+(255,), width=4)
        d.arc((415+drift, 650, 452+drift, 678), 0, 180, fill=GOLD+(255,), width=4)
        draw_tiles(d, 18.0)
    elif t < 29.0:
        chalk_text(d, (370+drift, 262), "x² − 4x + 3", 40)
        chalk_text(d, (370+drift, 362), "= (x − 2)² − 1", 39, GOLD)
        chalk_text(d, (370+drift, 442), "complete the square", 27, (220, 235, 215, 255), mono=False)
        # Four tiles lock into a compact square; the negative-one tile sits below.
        draw_tiles(d, 18.0)
        d.rounded_rectangle((482+drift, 1085, 548+drift, 1151), radius=8,
                            fill=(79, 103, 147, 255), outline=(196, 217, 255, 255), width=3)
        centered(d, (515+drift, 1118), "−1", font(28, bold=True, mono=True), WHITE)
    else:
        chalk_text(d, (370+drift, 239), "y = (x − 2)² − 1", 39, GOLD)
        draw_graph(d, t, vertex=True)
        chalk_text(d, (370+drift, 322), "minimum = −1", 29, GOLD)

    # Warm tabletop and prop light: the tiles and chalk glow, but remain readable.
    # Character and props sit in the same room; captions are the only screen-space text.
    crop_x = max(0, min(48, cam_x))
    frame = im.crop((crop_x, 0, crop_x+W, H)).convert("RGB")
    return frame


def current_caption(t):
    for start, end, word in CAPTIONS:
        if start <= t < end:
            return word
    return ""


def add_caption(frame, word):
    if not word:
        return frame
    layer = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = font(45, bold=True)
    # One word, centered around 61% of frame height, outlined for contrast.
    centered(d, (W//2, 788), word, f, WHITE, stroke_width=5, stroke_fill=(12, 10, 14, 255))
    shadow = Image.new("RGBA", frame.size, (0,0,0,0))
    sd = ImageDraw.Draw(shadow)
    centered(sd, (W//2+2, 792), word, f, (0,0,0,140), stroke_width=8, stroke_fill=(0,0,0,180))
    shadow = shadow.filter(ImageFilter.GaussianBlur(3))
    layer = Image.alpha_composite(shadow, layer)
    return Image.alpha_composite(frame.convert("RGBA"), layer).convert("RGB")


def main():
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s:v", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-metadata", "title=The Curve Has a Floor — silent draft",
        "-metadata", "comment=Silent captioned animation; captions use estimated timings pending voice selection",
        str(OUT),
    ]
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    total = int(DURATION*FPS)
    try:
        for i in range(total):
            t = i/FPS
            frame = draw_scene(t)
            frame = add_caption(frame, current_caption(t))
            proc.stdin.write(frame.tobytes())
    except BrokenPipeError:
        pass
    finally:
        if proc.stdin:
            proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
    rc = proc.wait()
    if rc:
        raise RuntimeError(err[-4000:])
    print(f"Rendered {OUT} ({OUT.stat().st_size:,} bytes), {total} frames at {FPS} fps")

if __name__ == "__main__":
    main()
