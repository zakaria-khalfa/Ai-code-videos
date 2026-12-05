#!/usr/bin/env python3
"""Render a second, slower reference-study-inspired cut of the 3AS lesson.

Uses the original lesson's custom-designed scenes, with the references' paced,
sequential card reveals, longer reading holds, 30 fps output, and a distinct
high-contrast mathematical end card. Requires requirements-video.txt.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter
import imageio_ffmpeg

import render_3as_maths as lesson

OUT = Path(__file__).with_name("3as-derivative-variations-reference-cut.mp4")
FPS = 30
CROSSFADE = 0.16
REVEAL = 0.68
# Extra dwell on the derivative, sign analysis, variation table, and recap.
DURATIONS = [2.0, 1.9, 1.65, 1.65, 1.85, 2.15, 2.0, 1.85,
             1.85, 2.05, 2.05, 2.5, 1.7, 1.8, 2.2, 2.6]
OUTRO_DURATION = 3.8
W, H = lesson.W, lesson.H


def outro(progress: float) -> Image.Image:
    """Original navy math end card; reveals the conclusion in three beats."""
    p = max(0.0, min(1.0, progress))
    lesson.ANIM_PROGRESS = p
    lesson.TEXT_INDEX = 0
    lesson.POP_INDEX = 0
    img = Image.new("RGBA", (W, H), (10, 38, 62, 255))
    lesson.ACTIVE_IMAGE = img
    # Deep blue radial-like glow, softened so the centered typography stays clear.
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((130, 140, 590, 650), fill=(32, 107, 155, 150))
    glow = glow.filter(ImageFilter.GaussianBlur(105))
    img.alpha_composite(glow)
    d = ImageDraw.Draw(img)
    d.rectangle((72, 160, 648, 165), fill=(246, 164, 57, 255))

    # Circle badge arrives before the conclusion, like the reference end slates.
    pop = min(1.0, p / .24)
    radius = int(72 * (.72 + .28 * pop))
    cx, cy = 360, 400
    d.ellipse((cx-radius, cy-radius, cx+radius, cy+radius),
              fill=(248, 251, 255, 255), outline=(246, 164, 57, 255), width=4)
    lesson.center(d, (cx, cy-5), "f′", 72, color=lesson.NAVY, bold=True, mono=True)
    lesson.center(d, (cx, cy+45), "3AS", 17, color=(177, 132, 56), bold=True)

    if p > .26:
        a = min(1.0, (p-.26)/.20)
        d.rounded_rectangle((225, 535, 495, 592), radius=28,
                            fill=(246, 164, 57, int(255*a)))
        lesson.center(d, (360, 563), "الخلاصة", 25,
                      color=(255,255,255), bold=True, rtl=True)
    if p > .48:
        a = min(1.0, (p-.48)/.20)
        d.rounded_rectangle((100, 650, 620, 755), radius=23,
                            fill=(255,255,255,int(245*a)))
        lesson.center(d, (360, 690), "f′(x) < 0  ثم  f′(x) > 0", 27,
                      color=lesson.NAVY, bold=True, mono=True)
        lesson.center(d, (360, 730), "متناقصة ثم متزايدة", 24,
                      color=lesson.INK, bold=True, rtl=True)
    if p > .70:
        a = min(1.0, (p-.70)/.20)
        d.rounded_rectangle((171, 815, 549, 875), radius=30,
                            fill=(45,169,124,int(255*a)))
        lesson.center(d, (360, 845), "القيمة الصغرى = −1 عند x = 2", 21,
                      color=(255,255,255), bold=True, rtl=True)
    lesson.center(d, (360, 1015), "بالتوفيق في البكالوريا", 26,
                  color=(237,244,250), bold=True, rtl=True)
    return img.convert("RGB")


def render():
    lesson.BASE_IMAGE = lesson.base()
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s:v", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
           "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", "-metadata",
           "title=3AS Maths — dérivée et variations (reference-inspired cut)",
           "-metadata", "comment=Silent 30 fps lesson with paced sequential reveals",
           str(OUT)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    prior = None
    fade_frames = max(1, round(CROSSFADE * FPS))
    timeline = [("scene", i, duration) for i, duration in enumerate(DURATIONS)]
    timeline.append(("outro", 0, OUTRO_DURATION))
    try:
        for kind, index, duration in timeline:
            count = max(1, round(duration * FPS))
            last = None
            for frame_no in range(count):
                phase = min(1.0, (frame_no / FPS) / REVEAL)
                frame = lesson.scene(index, phase) if kind == "scene" else outro(phase)
                if prior is not None and frame_no < fade_frames:
                    frame = Image.blend(prior, frame, (frame_no + 1) / fade_frames)
                proc.stdin.write(frame.tobytes())
                last = frame
            prior = last.copy() if last is not None else prior
    except BrokenPipeError:
        pass
    finally:
        proc.stdin.close()
    error = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
    code = proc.wait()
    if code:
        raise RuntimeError(error[-5000:])
    print(f"Rendered {OUT} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    render()
