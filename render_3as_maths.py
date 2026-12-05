#!/usr/bin/env python3
"""Render a short, original 3AS maths explainer in the Reel-inspired visual style.

Requires Pillow, imageio-ffmpeg, arabic-reshaper, and python-bidi.
Run: python render_3as_maths.py
"""
from __future__ import annotations

import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display
import imageio_ffmpeg

W, H = 720, 1280
FPS = 24
FADE = 0.18
REVEAL_SECONDS = 0.72
OUT = Path(__file__).with_name("3as-derivative-variations.mp4")

NAVY = (25, 58, 83)
INK = (29, 42, 58)
BLUE = (40, 103, 157)
ORANGE = (246, 164, 57)
GREEN = (45, 169, 124)
PALE = (239, 245, 255)
MUTED = (119, 132, 150)
RED = (209, 88, 99)
WHITE = (255, 255, 255)

FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
ANIM_PROGRESS = 1.0
TEXT_INDEX = 0
POP_INDEX = 0
ACTIVE_IMAGE: Image.Image | None = None
BASE_IMAGE: Image.Image | None = None


def clamp(value, lo=0.0, hi=1.0):
    return max(lo, min(hi, value))


def font(size: int, bold: bool = False, mono: bool = False):
    path = FONT_MONO if mono else FONT_BOLD if bold else FONT_REG
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def ar_visual(text: str) -> str:
    """Shape and reorder Arabic for Pillow builds without libraqm."""
    return get_display(arabic_reshaper.reshape(text))


def follower_text(image: Image.Image, xy: tuple[int, int], value: str, fnt,
                  color, rtl=False, outline_to_solid=False):
    """Character-staggered reveal: a lightweight Text+ Follower-style treatment."""
    global TEXT_INDEX
    x, y = xy
    draw = ImageDraw.Draw(image)
    if outline_to_solid:
        draw.text((x, y), value, font=fnt, fill=PALE, stroke_width=2,
                  stroke_fill=INK, anchor="mm")
    if ANIM_PROGRESS >= 0.999:
        draw.text((x, y), value, font=fnt, fill=color, anchor="mm")
        TEXT_INDEX += 1
        return

    # A very brief RGB split on the key derivative title, settling back to crisp type.
    if value.startswith("f′(x)") and ANIM_PROGRESS < 0.22:
        ghost = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(ghost)
        fade = int(78 * (1 - ANIM_PROGRESS / .22))
        gd.text((x - 3, y), value, font=fnt, fill=(225, 62, 78, fade), anchor="mm")
        gd.text((x + 3, y), value, font=fnt, fill=(58, 166, 215, fade), anchor="mm")
        image.alpha_composite(ghost)

    adv = [draw.textlength(ch, font=fnt) for ch in value]
    total = max(1, sum(adv))
    layer_h = max(48, int(getattr(fnt, "size", 24) * 1.65))
    layer_w = max(16, int(math.ceil(total + 8)))
    layer = Image.new("RGBA", (layer_w, layer_h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    delay = min(TEXT_INDEX * .0025, .08)
    letter_count = max(1, sum(1 for ch in value if not ch.isspace()))
    cursor = 4.0
    visible_rank = 0
    for i, (ch, width) in enumerate(zip(value, adv)):
        if ch.isspace():
            cursor += width
            continue
        visual_pos = visible_rank
        rank = letter_count - 1 - visual_pos if rtl else visual_pos
        visible_rank += 1
        t = clamp((ANIM_PROGRESS - delay - rank * .014) / .19)
        if t <= 0:
            cursor += width
            continue
        eased = 1 - (1 - t) ** 2
        alpha = int(255 * eased)
        rgba = tuple(color[:3]) + (alpha,)
        lift = int((1 - eased) * 4)
        ld.text((cursor + width / 2, layer_h / 2 - lift), ch, font=fnt,
                fill=rgba, anchor="mm")
        cursor += width
    left = int(round(x - total / 2 - 4))
    top = int(round(y - layer_h / 2))
    image.alpha_composite(layer, (left, top))
    TEXT_INDEX += 1


def center(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, size: int,
           color=INK, bold=False, rtl=False, mono=False, anchor="mm",
           outline_to_solid=False):
    value = ar_visual(text) if rtl else text
    fnt = font(size, bold, mono)
    if anchor != "mm" or ACTIVE_IMAGE is None:
        draw.text(xy, value, font=fnt, fill=color, anchor=anchor)
        return
    follower_text(ACTIVE_IMAGE, xy, value, fnt, color, rtl=rtl,
                  outline_to_solid=outline_to_solid)


def rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def pop_scale(index: int):
    delay = min(index * .035, .20)
    t = clamp((ANIM_PROGRESS - delay) / .55)
    if t >= 1:
        return 1.0
    elastic = 1 + (2 ** (-10 * t)) * math.sin((t * 10 - .75) * (2 * math.pi / 3))
    return .82 + .18 * clamp(elastic, 0, 1.15)


def scaled_box(box, scale):
    x1, y1, x2, y2 = box
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    return (int(cx - (x2 - x1) * scale / 2), int(cy - (y2 - y1) * scale / 2),
            int(cx + (x2 - x1) * scale / 2), int(cy + (y2 - y1) * scale / 2))


def pop_round(draw, box, radius, fill, outline=None, width=1):
    global POP_INDEX
    scale = pop_scale(POP_INDEX)
    POP_INDEX += 1
    live = scaled_box(box, scale)
    rounded(draw, live, max(1, int(radius * scale)), fill, outline, max(1, int(width * scale)))


def card(image: Image.Image, box, radius=22, fill=WHITE, shadow_alpha=30):
    global POP_INDEX
    scale = pop_scale(POP_INDEX)
    POP_INDEX += 1
    live = scaled_box(box, scale)
    x1, y1, x2, y2 = live
    r = max(1, int(radius * scale))
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((x1, y1 + 8, x2, y2 + 8), radius=r,
                        fill=(222, 230, 241, 255))
    d.rounded_rectangle(live, radius=r, fill=fill + (255,) if len(fill) == 3 else fill)


def base() -> Image.Image:
    image = Image.new("RGBA", (W, H), PALE + (255,))
    # Soft cool and warm glows, matching the airy reference without copying its branding.
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-260, 890, 280, 1470), fill=(255, 224, 192, 105))
    gd.ellipse((480, -300, 950, 270), fill=(222, 237, 255, 95))
    glow = glow.filter(ImageFilter.GaussianBlur(115))
    image.alpha_composite(glow)
    dots = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dots)
    for y in range(14, H, 17):
        for x in range(12, W, 17):
            dd.ellipse((x, y, x + 1, y + 1), fill=(64, 87, 118, 18))
    image.alpha_composite(dots)
    ImageDraw.Draw(image).rounded_rectangle((610, 1274, 720, 1290), radius=6, fill=ORANGE)
    return image


def draw_header(image: Image.Image, stage: int):
    d = ImageDraw.Draw(image)
    # Five small exam markers, in the same compact rhythm as the supplied reel.
    x0, y0 = 220, 122
    pop_round(d, (x0, y0, x0 + 73, y0 + 43), 14, (255, 255, 255), (240, 213, 169), 2)
    center(d, (x0 + 36, y0 + 21), "3AS", 17, color=(178, 126, 45), bold=True)
    for index, number in enumerate((4, 3, 2, 1)):
        x = x0 + 84 + index * 50
        active = number == 1
        pop_round(d, (x, y0, x + 42, y0 + 43), 13,
                  NAVY if active else (255, 255, 255),
                  NAVY if active else (222, 228, 236), 2)
        center(d, (x + 21, y0 + 21), str(number), 21 if not active else 24,
               WHITE if active else (158, 169, 184), bold=True)
    # Heading plus numbered tile.
    center(d, (331, 224), "المشتقة", 38, color=INK, bold=True, rtl=True,
           outline_to_solid=True)
    pop_round(d, (476, 190, 540, 254), 19, BLUE)
    center(d, (508, 222), "1", 39, color=WHITE, bold=True)
    pill(d, (360, 309), "Dérivée & variations", ORANGE, WHITE, 23, bold=True,
         horizontal=22, vertical=10)


def pill(draw, center_xy, label, fill, color=WHITE, size=23, bold=True,
         horizontal=18, vertical=10, rtl=False):
    global POP_INDEX
    value = ar_visual(label) if rtl else label
    f = font(size, bold)
    bbox = draw.textbbox((0, 0), value, font=f, anchor="lt")
    width = bbox[2] - bbox[0] + horizontal * 2
    height = bbox[3] - bbox[1] + vertical * 2
    x, y = center_xy
    scale = pop_scale(POP_INDEX)
    POP_INDEX += 1
    width, height = int(width * scale), int(height * scale)
    rounded(draw, (x - width // 2, y - height // 2, x + width // 2, y + height // 2),
            height // 2, fill)
    center(draw, (x, y), label, size, color=color, bold=bold, rtl=rtl)


def add_arabic(draw, y, text, size=28, color=INK, x=360, bold=True):
    center(draw, (x, y), text, size, color=color, bold=bold, rtl=True)


def formula_card(image, y, formula, label=None, accent=BLUE, formula_size=39,
                 write_line=False, glitch=False):
    card(image, (56, y, 664, y + 116), radius=22)
    d = ImageDraw.Draw(image)
    if label:
        add_arabic(d, y + 31, label, size=21, color=accent, x=360)
        center(d, (360, y + 77), formula, formula_size, color=INK, bold=True, mono=True)
    else:
        center(d, (360, y + 58), formula, formula_size, color=INK, bold=True, mono=True)
    if write_line:
        p = clamp((ANIM_PROGRESS - .20) / .62)
        start_x, end_x = 235, 485
        d.line((start_x, y + 99, start_x + (end_x - start_x) * p, y + 99),
               fill=accent, width=3)


def draw_write_on(image: Image.Image, text: str, center_xy: tuple[int, int]):
    """Mask-Paint-inspired write-on using a slanted serif note and drawn underline."""
    x, y = center_xy
    fnt = ImageFont.truetype(FONT_SERIF, 25)
    measure = ImageDraw.Draw(image)
    width = int(measure.textlength(text, font=fnt) + 28)
    height = 58
    raw = Image.new("RGBA", (width + 24, height), (0, 0, 0, 0))
    rd = ImageDraw.Draw(raw)
    rd.text((8, 8), text, font=fnt, fill=BLUE + (255,))
    raw = raw.transform((width + 24, height), Image.Transform.AFFINE,
                        (1, -.18, 8, 0, 1, 0), resample=Image.Resampling.BICUBIC)
    progress = clamp((ANIM_PROGRESS - .17) / .62)
    reveal_width = int(raw.width * progress)
    if reveal_width > 0:
        crop = raw.crop((0, 0, reveal_width, height))
        image.alpha_composite(crop, (int(x - raw.width / 2), int(y - height / 2)))
    line_draw = ImageDraw.Draw(image)
    line_len = int((width - 12) * progress)
    if line_len > 0:
        pts = [(x - width // 2 + 6 + i, y + 21 + math.sin(i / 13) * 2)
               for i in range(line_len)]
        if len(pts) > 1:
            line_draw.line(pts, fill=ORANGE, width=2)


def draw_reveal_line(draw: ImageDraw.ImageDraw, start, end, progress, color=ORANGE, width=3):
    t = clamp(progress)
    x1, y1 = start
    x2, y2 = end
    draw.line((x1, y1, x1 + (x2 - x1) * t, y1 + (y2 - y1) * t),
              fill=color, width=width)


def draw_reveal_arrow(draw: ImageDraw.ImageDraw, start, end, progress, color=ORANGE, width=3):
    p = clamp(progress)
    draw_reveal_line(draw, start, end, p, color, width)
    if p > .92:
        x1, y1 = start
        x2, y2 = end
        angle = math.atan2(y2 - y1, x2 - x1)
        tip = (x2, y2)
        length = 12
        left = (x2 - length * math.cos(angle - .55), y2 - length * math.sin(angle - .55))
        right = (x2 - length * math.cos(angle + .55), y2 - length * math.sin(angle + .55))
        draw.polygon((tip, left, right), fill=color)


def draw_check(image: Image.Image, x: int, y: int, progress: float):
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((x - 21, y - 21, x + 21, y + 21), radius=10,
                        outline=GREEN, width=3)
    p = clamp(progress)
    first = (x - 11, y + 1)
    elbow = (x - 3, y + 9)
    end = (x + 13, y - 10)
    if p <= .48:
        draw_reveal_line(d, first, elbow, p / .48, GREEN, 4)
    else:
        d.line((first, elbow), fill=GREEN, width=4)
        draw_reveal_line(d, elbow, end, (p - .48) / .52, GREEN, 4)


def draw_pip_graph(image: Image.Image, progress: float):
    """Pop a tiny original parabola graph into the closing frame as PiP."""
    t = clamp(progress)
    if t < .12:
        return
    scale = .45 + .55 * clamp(t * 1.5)
    x, y, w, h = 477, 903, 190 * scale, 180 * scale
    box = (int(x), int(y), int(x + w), int(y + h))
    card(image, box, radius=17, shadow_alpha=45)
    d = ImageDraw.Draw(image)
    left, top, right, bottom = box[0] + 23, box[1] + 19, box[2] - 17, box[3] - 20
    # Axes for f(x)=(x-2)^2-1, with the vertex explicitly marked.
    def px(a): return left + (a / 4) * (right - left)
    def py(b): return bottom - ((b + 1) / 6) * (bottom - top)
    d.line((left, py(0), right, py(0)), fill=(157, 171, 190), width=2)
    d.line((px(0), top, px(0), bottom), fill=(157, 171, 190), width=2)
    pts = []
    limit = max(2, int(60 * t))
    for i in range(limit + 1):
        a = 4 * i / 60
        b = a * a - 4 * a + 3
        pts.append((px(a), py(b)))
    if len(pts) > 1:
        d.line(pts, fill=BLUE, width=4, joint="curve")
    vx, vy = px(2), py(-1)
    d.ellipse((vx - 6, vy - 6, vx + 6, vy + 6), fill=ORANGE, outline=WHITE, width=2)



def small_card(image, box, title, content, tint=BLUE, content_size=28, rtl_title=True):
    card(image, box, radius=19)
    d = ImageDraw.Draw(image)
    x1, y1, x2, y2 = box
    add_arabic(d, y1 + 31, title, size=21, color=tint, x=(x1 + x2) // 2, bold=True)
    center(d, ((x1 + x2) // 2, y1 + (y2 - y1) * .66), content,
           content_size, color=INK, bold=True, mono=any(c.isascii() and c.isalpha() for c in content))


def scene(index: int, progress: float = 1.0) -> Image.Image:
    global ANIM_PROGRESS, TEXT_INDEX, POP_INDEX, ACTIVE_IMAGE
    ANIM_PROGRESS = clamp(progress)
    TEXT_INDEX = 0
    POP_INDEX = 0
    image = (BASE_IMAGE.copy() if BASE_IMAGE is not None else base())
    ACTIVE_IMAGE = image
    draw_header(image, index)
    d = ImageDraw.Draw(image)

    if index == 0:
        pill(d, (360, 418), "3AS • ANALYSE", (255, 255, 255), NAVY, 19,
             horizontal=19, vertical=9)
        card(image, (56, 474, 664, 660), radius=24)
        center(d, (360, 535), "f(x) = x² − 4x + 3", 42, color=NAVY, bold=True, mono=True)
        add_arabic(d, 605, "كيف نحدد أين تتناقص الدالة وأين تتزايد؟", size=26)
        add_arabic(d, 774, "من إشارة المشتقة إلى جدول التغيّرات", size=27, color=BLUE)
        pill(d, (360, 860), "خطوة بخطوة", NAVY, WHITE, 21, rtl=True)

    elif index == 1:
        add_arabic(d, 405, "لدينا الدالة التالية", size=27)
        formula_card(image, 454, "f(x) = x² − 4x + 3", formula_size=40)
        add_arabic(d, 640, "نبدأ بحساب المشتقة", size=27, color=BLUE)
        pill(d, (360, 722), "Règle : on dérive terme par terme", NAVY, WHITE,
             19, horizontal=22, vertical=11, rtl=False)

    elif index in (2, 3, 4):
        add_arabic(d, 393, "نشتق كل حدّ على حدة", size=27)
        rows = [("(x²)' = 2x", "مشتقة حدّ التربيع", BLUE),
                ("(−4x)' = −4", "مشتقة الحدّ الخطي", ORANGE),
                ("(3)' = 0", "مشتقة الثابت", GREEN)]
        visible = index - 1
        for row in range(min(visible, 3)):
            y = 440 + row * 132
            small_card(image, (56, y, 664, y + 108), rows[row][1], rows[row][0],
                       tint=rows[row][2], content_size=31)
        if index == 4:
            pill(d, (360, 874), "النتيجة", ORANGE, WHITE, 20, rtl=True)

    elif index == 5:
        add_arabic(d, 408, "إذن مشتقة الدالة هي", size=27)
        formula_card(image, 464, "f′(x) = 2x − 4", label="النتيجة", accent=ORANGE,
                     formula_size=43, write_line=True)
        draw_write_on(image, "Factoriser…", (360, 674))
        formula_card(image, 730, "f′(x) = 2(x − 2)", formula_size=40)

    elif index == 6:
        add_arabic(d, 405, "نبحث عن إشارة المشتقة", size=27)
        formula_card(image, 458, "f′(x) = 2(x − 2)", formula_size=39)
        card(image, (56, 621, 664, 746), radius=22)
        add_arabic(d, 653, "نحلّ المعادلة", size=24)
        center(d, (360, 709), "2(x − 2) = 0   ⇔   x = 2", 28, color=NAVY, bold=True, mono=True)
        pill(d, (360, 825), "الجذر الحاسم: x = 2", BLUE, WHITE, 22, rtl=True)

    elif index in (7, 8):
        add_arabic(d, 404, "جدول إشارة المشتقة", size=28)
        # Three-column sign table.
        card(image, (56, 461, 664, 707), radius=22)
        d = ImageDraw.Draw(image)
        cols = [155, 360, 565]
        center(d, (cols[0], 503), "−∞", 28, color=MUTED, bold=True, mono=True)
        center(d, (cols[1], 503), "2", 29, color=ORANGE, bold=True)
        center(d, (cols[2], 503), "+∞", 28, color=MUTED, bold=True, mono=True)
        d.line((103, 540, 617, 540), fill=(229, 234, 242), width=2)
        add_arabic(d, 584, "x", size=24, x=93, color=BLUE)
        add_arabic(d, 652, "المشتقة", size=20, x=100, color=BLUE)
        center(d, (cols[0], 652), "−", 39, color=RED, bold=True)
        center(d, (cols[1], 652), "0", 30, color=ORANGE, bold=True)
        center(d, (cols[2], 652), "+", 39, color=GREEN, bold=True)
        draw_reveal_line(d, (cols[1], 524), (cols[1], 686),
                         clamp((ANIM_PROGRESS - .15) / .65), ORANGE, 2)
        if index == 7:
            pill(d, (360, 809), "قبل 2: المشتقة سالبة", (255, 239, 241), RED, 22, rtl=True)
        else:
            pill(d, (360, 809), "بعد 2: المشتقة موجبة", (231, 249, 241), GREEN, 22, rtl=True)

    elif index == 9:
        add_arabic(d, 401, "إشارة المشتقة تحدد التغيّر", size=26)
        small_card(image, (56, 456, 664, 610), "على المجال ]−∞، 2]", "f′(x) < 0  →  décroissante", tint=RED, content_size=25)
        small_card(image, (56, 634, 664, 788), "على المجال [2، +∞[", "f′(x) > 0  →  croissante", tint=GREEN, content_size=25)
        pill(d, (360, 866), "تغيّر الاتجاه عند x = 2", NAVY, WHITE, 21, rtl=True)

    elif index == 10:
        add_arabic(d, 402, "نحسب القيمة عند نقطة التغيّر", size=26)
        card(image, (56, 465, 664, 645), radius=22)
        center(d, (360, 520), "f(2) = 2² − 4 × 2 + 3", 31, color=INK, bold=True, mono=True)
        center(d, (360, 584), "= 4 − 8 + 3 = −1", 34, color=NAVY, bold=True, mono=True)
        pill(d, (360, 722), "القيمة الصغرى", ORANGE, WHITE, 23, rtl=True)
        add_arabic(d, 804, "تتحقق عند x = 2", size=26, color=BLUE)

    elif index == 11:
        add_arabic(d, 395, "جدول التغيّرات", size=30)
        card(image, (48, 450, 672, 765), radius=22)
        d = ImageDraw.Draw(image)
        # Table labels and dividers; arrows show decrease then increase.
        x_label, x_left, x_mid, x_right = 115, 255, 410, 568
        y1, y2, y3 = 497, 589, 690
        d.line((83, 544, 637, 544), fill=(227, 233, 242), width=2)
        d.line((83, 635, 637, 635), fill=(227, 233, 242), width=2)
        for y, label in [(y1, "x"), (y2, "f′(x)"), (y3, "f(x)")]:
            center(d, (x_label, y), label, 24, color=BLUE, bold=True, mono=True)
        for x, value in [(x_left, "−∞"), (x_mid, "2"), (x_right, "+∞")]:
            center(d, (x, y1), value, 25, color=INK, bold=True, mono=True)
        center(d, (x_left, y2), "−", 30, color=RED, bold=True)
        center(d, (x_mid, y2), "0", 28, color=ORANGE, bold=True)
        center(d, (x_right, y2), "+", 30, color=GREEN, bold=True)
        center(d, (x_left + 45, y3), "+∞", 25, color=MUTED, bold=True, mono=True)
        center(d, (x_mid, y3), "−1", 29, color=ORANGE, bold=True, mono=True)
        center(d, (x_right - 42, y3), "+∞", 25, color=MUTED, bold=True, mono=True)
        center(d, (335, y3 - 3), "↘", 38, color=RED, bold=True)
        center(d, (485, y3 - 3), "↗", 38, color=GREEN, bold=True)
        draw_reveal_line(d, (x_mid, 555), (x_mid, 746),
                         clamp((ANIM_PROGRESS - .15) / .65), ORANGE, 2)
        pill(d, (360, 833), "صغرى الدالة: −1", ORANGE, WHITE, 22, rtl=True)

    elif index in (12, 13, 14):
        add_arabic(d, 403, "الخلاصة في ثلاث خطوات", size=28)
        items = [
            ("1", "احسب المشتقة", BLUE),
            ("2", "ادرس إشارة المشتقة", ORANGE),
            ("3", "أنشئ جدول التغيّرات", GREEN),
        ]
        count = index - 11
        for row, (number, label, color) in enumerate(items[:count]):
            y = 470 + row * 145
            card(image, (56, y, 664, y + 112), radius=22)
            d = ImageDraw.Draw(image)
            pop_round(d, (85, y + 25, 145, y + 85), 18, color)
            center(d, (115, y + 55), number, 29, color=WHITE, bold=True)
            add_arabic(d, y + 56, label, size=25, x=420, color=INK)
            check_phase = 1.0 if row < count - 1 else clamp((ANIM_PROGRESS - .18) / .55)
            draw_check(image, 615, y + 56, check_phase)
        if index == 14:
            pill(d, (360, 931), "إشارة f′  ⟹  اتجاه التغيّر", NAVY, WHITE, 21)

    elif index == 15:
        add_arabic(d, 433, "من إشارة المشتقة نقرأ التغيّرات", size=26)
        card(image, (56, 500, 664, 705), radius=24)
        d = ImageDraw.Draw(image)
        pill(d, (216, 558), "متناقصة", BLUE, WHITE, 23, rtl=True)
        center(d, (216, 625), "]−∞, 2]", 25, color=INK, bold=True, mono=True)
        pill(d, (506, 558), "متزايدة", GREEN, WHITE, 23, rtl=True)
        center(d, (506, 625), "[2, +∞[", 25, color=INK, bold=True, mono=True)
        pill(d, (360, 797), "القيمة الصغرى = −1", ORANGE, WHITE, 24, rtl=True)
        add_arabic(d, 954, "الرأس: (2، −1)", size=23, x=355, color=BLUE)
        draw_pip_graph(image, clamp((ANIM_PROGRESS - .25) / .65))
        draw_reveal_arrow(d, (432, 970), (568, 1057),
                          clamp((ANIM_PROGRESS - .35) / .5), ORANGE, 3)
        add_arabic(d, 1110, "بالتوفيق في البكالوريا", size=27, color=NAVY)

    return image.convert("RGB")


# Durations for progressive reveals; the last recap screen stays up for reading.
DURATIONS = [1.55, 1.65, 1.25, 1.25, 1.4, 1.55, 1.6, 1.5, 1.6,
             1.8, 1.8, 2.1, 1.3, 1.4, 1.8, 2.2]


def main():
    global BASE_IMAGE
    BASE_IMAGE = base()
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    args = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s:v", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
        "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", "-metadata",
        "title=3AS Maths — dérivée et variations", "-metadata",
        "comment=Original animated study video rendered from the included Pillow source",
        str(OUT),
    ]
    process = subprocess.Popen(args, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert process.stdin is not None
    previous = None
    dissolve_frames = max(1, round(FADE * FPS))
    try:
        for index, duration in enumerate(DURATIONS):
            count = max(1, round(duration * FPS))
            final_frame = None
            for frame_no in range(count):
                phase = clamp((frame_no / FPS) / REVEAL_SECONDS)
                frame = scene(index, phase)
                if previous is not None and frame_no < dissolve_frames:
                    frame = Image.blend(previous, frame, (frame_no + 1) / dissolve_frames)
                process.stdin.write(frame.tobytes())
                final_frame = frame
            previous = final_frame.copy() if final_frame is not None else previous
    except BrokenPipeError:
        pass
    finally:
        process.stdin.close()
    stderr = process.stderr.read().decode("utf-8", errors="replace") if process.stderr else ""
    return_code = process.wait()
    if return_code:
        raise RuntimeError(stderr[-5000:])
    print(f"Rendered {OUT} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
