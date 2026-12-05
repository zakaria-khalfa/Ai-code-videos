#!/usr/bin/env python3
"""Render the reel cover: one 3D frame, no captions, three words of type.

    python tools/thumb.py episodes/how-a-train-works 4.2
    python tools/thumb.py episodes/how-a-train-works 20.0 "gunmetal"

The cover is not a frame grab. A frame grab carries the subtitle and the shot
label, and a thumbnail has to carry three words that the title does not say
(youtube-agent-skill/yt-package: the title and the thumbnail are one unit, and
the thumbnail must not repeat the title). So this redraws the shot without the
chrome layer and sets its own type over a scrim.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from PIL import Image, ImageDraw

from engine import render
from engine.core import Canvas, font, FONT_BOLD, rgba
from engine.timeline import Ctx, Timeline
from engine.look import PAL, grade
from engine.stage import hex_rgb


def scrim(img: Image.Image, top=0.62, height=0.46) -> Image.Image:
    """A soft top scrim so white type holds contrast over the machine."""
    a = np.asarray(img, dtype=np.float32)
    h, w = a.shape[:2]
    ys = np.linspace(0, 1, h, dtype=np.float32)
    k = np.clip(1.0 - (ys - 0.0) / height, 0, 1) ** 1.6 * top
    a = a * (1.0 - k[:, None, None] * 0.82)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def cover(episode: str, t: float, out: str, words=("WHEELS", "DON'T PULL")):
    tl = Timeline(episode)
    shot = tl.shot_at(t)
    pal = tl.spec["style"]["palette"]
    c = Canvas(tl.width, tl.height, pal["bg"])
    c.img.paste(render.get_bg(shot.scene), (0, 0))
    render.SCENES[shot.scene](c, Ctx(shot, t - shot.start, t, poster=True))
    img = c.down()
    img = grade(img)
    img = scrim(img)

    d = ImageDraw.Draw(img, "RGBA")
    y = 470
    for i, line in enumerate(words):
        size = 108
        f = font(FONT_BOLD, size)
        wd = d.textlength(line, font=f)
        while wd > tl.width - 132 and size > 40:
            size -= 4
            f = font(FONT_BOLD, size)
            wd = d.textlength(line, font=f)
        col = rgba(PAL["accent"] if i else PAL["ink"], 1.0)
        d.text(((tl.width - wd) / 2, y), line, font=f, fill=col,
               stroke_width=int(size * 0.13), stroke_fill=rgba("#05080B", 0.92))
        y += int(size * 1.14)

    # the amber rule under the type, same as the hook cards
    ry = y + 22
    d.line([(tl.width / 2 - 60, ry), (tl.width / 2 + 60, ry)],
           fill=rgba(PAL["accent"], 0.95), width=4)

    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img.save(out, quality=93)
    print("cover:", out, img.size)
    return out


if __name__ == "__main__":
    ep = sys.argv[1] if len(sys.argv) > 1 else "episodes/how-a-train-works"
    at = float(sys.argv[2]) if len(sys.argv) > 2 else 4.2
    slug = os.path.splitext(os.path.basename(ep))[0]
    cover(ep, at, f"videos/{slug}-cover.jpg")
