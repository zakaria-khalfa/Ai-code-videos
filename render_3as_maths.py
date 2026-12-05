#!/usr/bin/env python3
"""Render a short, original 3AS maths explainer in the Reel-inspired visual style.

Requires Pillow, imageio-ffmpeg, arabic-reshaper, and python-bidi.
Run: python render_3as_maths.py
"""
from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display
import imageio_ffmpeg

W, H = 720, 1280
FPS = 30
FADE = 0.16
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


def font(size: int, bold: bool = False, mono: bool = False):
    path = FONT_MONO if mono else FONT_BOLD if bold else FONT_REG
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def ar_visual(text: str) -> str:
    """Shape and reorder Arabic for Pillow builds without libraqm."""
    return get_display(arabic_reshaper.reshape(text))


def center(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, size: int,
           color=INK, bold=False, rtl=False, mono=False, anchor="mm"):
    value = ar_visual(text) if rtl else text
    draw.text(xy, value, font=font(size, bold, mono), fill=color, anchor=anchor)


def rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def card(image: Image.Image, box, radius=22, fill=WHITE, shadow_alpha=30):
    shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    x1, y1, x2, y2 = box
    sd.rounded_rectangle((x1, y1 + 9, x2, y2 + 9), radius=radius,
                         fill=(30, 54, 80, shadow_alpha))
    shadow = shadow.filter(ImageFilter.GaussianBlur(15))
    image.alpha_composite(shadow)
    ImageDraw.Draw(image).rounded_rectangle(box, radius=radius, fill=fill)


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
    rounded(d, (x0, y0, x0 + 73, y0 + 43), 14, (255, 255, 255), (240, 213, 169), 2)
    center(d, (x0 + 36, y0 + 21), "3AS", 17, color=(178, 126, 45), bold=True)
    for index, number in enumerate((4, 3, 2, 1)):
        x = x0 + 84 + index * 50
        active = number == 1
        rounded(d, (x, y0, x + 42, y0 + 43), 13,
                NAVY if active else (255, 255, 255),
                NAVY if active else (222, 228, 236), 2)
        center(d, (x + 21, y0 + 21), str(number), 21 if not active else 24,
               WHITE if active else (158, 169, 184), bold=True)
    # Heading plus numbered tile.
    center(d, (331, 224), "المشتقة", 38, color=INK, bold=True, rtl=True)
    rounded(d, (476, 190, 540, 254), 19, BLUE)
    center(d, (508, 222), "1", 39, color=WHITE, bold=True)
    pill(d, (360, 309), "Dérivée & variations", ORANGE, WHITE, 23, bold=True,
         horizontal=22, vertical=10)


def pill(draw, center_xy, label, fill, color=WHITE, size=23, bold=True,
         horizontal=18, vertical=10, rtl=False):
    value = ar_visual(label) if rtl else label
    f = font(size, bold)
    bbox = draw.textbbox((0, 0), value, font=f, anchor="lt")
    width = bbox[2] - bbox[0] + horizontal * 2
    height = bbox[3] - bbox[1] + vertical * 2
    x, y = center_xy
    rounded(draw, (x - width // 2, y - height // 2, x + width // 2, y + height // 2),
            height // 2, fill)
    draw.text((x, y), value, font=f, fill=color, anchor="mm")


def add_arabic(draw, y, text, size=28, color=INK, x=360, bold=True):
    center(draw, (x, y), text, size, color=color, bold=bold, rtl=True)


def formula_card(image, y, formula, label=None, accent=BLUE, formula_size=39):
    card(image, (56, y, 664, y + 116), radius=22)
    d = ImageDraw.Draw(image)
    if label:
        add_arabic(d, y + 31, label, size=21, color=accent, x=360)
        center(d, (360, y + 77), formula, formula_size, color=INK, bold=True, mono=True)
    else:
        center(d, (360, y + 58), formula, formula_size, color=INK, bold=True, mono=True)


def small_card(image, box, title, content, tint=BLUE, content_size=28, rtl_title=True):
    card(image, box, radius=19)
    d = ImageDraw.Draw(image)
    x1, y1, x2, y2 = box
    add_arabic(d, y1 + 31, title, size=21, color=tint, x=(x1 + x2) // 2, bold=True)
    center(d, ((x1 + x2) // 2, y1 + (y2 - y1) * .66), content,
           content_size, color=INK, bold=True, mono=any(c.isascii() and c.isalpha() for c in content))


def scene(index: int) -> Image.Image:
    image = base()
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
        formula_card(image, 464, "f′(x) = 2x − 4", label="النتيجة", accent=ORANGE, formula_size=43)
        pill(d, (360, 674), "On factorise", NAVY, WHITE, 19)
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
        d.line((cols[1], 524, cols[1], 686), fill=(245, 164, 57, 135), width=2)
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
        d.line((x_mid, 555, x_mid, 746), fill=(245, 164, 57, 145), width=2)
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
            rounded(d, (85, y + 25, 145, y + 85), 18, color)
            center(d, (115, y + 55), number, 29, color=WHITE, bold=True)
            add_arabic(d, y + 56, label, size=25, x=420, color=INK)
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
        add_arabic(d, 887, "عند x = 2", size=25, color=BLUE)
        add_arabic(d, 1010, "بالتوفيق في البكالوريا", size=27, color=NAVY)

    return image.convert("RGB")


# Durations for progressive reveals; the last recap screen stays up for reading.
DURATIONS = [1.55, 1.65, 1.25, 1.25, 1.4, 1.55, 1.6, 1.5, 1.6,
             1.8, 1.8, 2.1, 1.3, 1.4, 1.8, 2.2]


def main():
    frames = [scene(i) for i in range(len(DURATIONS))]
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(prefix="3as-maths-") as tmp:
        paths = []
        for i, frame in enumerate(frames):
            path = Path(tmp) / f"slide-{i:02d}.png"
            frame.save(path, format="PNG", optimize=True)
            paths.append(path)
        args = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
        for path, duration in zip(paths, DURATIONS):
            args += ["-loop", "1", "-framerate", str(FPS), "-t", f"{duration:.3f}", "-i", str(path)]
        filters = []
        last = "0:v"
        for i in range(1, len(paths)):
            out = f"xf{i}"
            offset = sum(DURATIONS[:i]) - i * FADE
            filters.append(
                f"[{last}][{i}:v]xfade=transition=fade:duration={FADE}:offset={offset:.3f}[{out}]"
            )
            last = out
        args += [
            "-filter_complex", ";".join(filters), "-map", f"[{last}]", "-an",
            "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-metadata", "title=3AS Maths — dérivée et variations",
            "-metadata", "comment=Original study video rendered from the included Pillow source",
            str(OUT),
        ]
        result = subprocess.run(args, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stderr[-5000:])
    print(f"Rendered {OUT} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
