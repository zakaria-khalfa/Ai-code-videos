# Reel study recreation

A small, responsive HTML/CSS/JS recreation of the supplied Instagram Reel frames. It includes the opening SmartStudyDZ score/claim teaser, the first lesson (direct questions / lexical field), and the visible start of lesson two (author presence), with timed reveals, progressive highlights, a blur transition, and a working copy button.

`reel-study-recreation.mp4` is a silent, 720×1280 H.264 study cut made from all 39 ordered screenshots supplied in the conversation, with short dissolves between captures. The browser recreation is independently animated from HTML/CSS/JS.

## Run locally

Open `index.html` in a browser, or run a static server from this folder, for example:

```sh
python3 -m http.server 4173 --bind 0.0.0.0
```

The animation loops automatically. Hover or focus the circular replay control in the lower-right corner to restart the sequence. Click the Arabic copy button to copy the three answer cues.

The supplied frames show the score teaser, question one, and the visible opening of question two. The recreation follows only that material and does not invent the unseen remainder of the Reel.

## Original 3AS maths video

`3as-derivative-variations.mp4` is a separate, original silent vertical lesson on studying the variations of `f(x) = x² − 4x + 3`. It follows the Reel-inspired visual language—pale dotted background, navy/orange chips, rounded white cards, and progressive reveals—without reusing the Reel screenshots. The Arabic/French explanation derives `f′(x) = 2(x − 2)`, finds the sign change at `x = 2`, and concludes that the minimum is `−1`. Its animation uses follower-style character reveals, elastic card/chip pops, outline-to-solid heading text, a write-on underline, a brief derivative glitch, animated dividers/checkmarks, and a pop-in parabola PiP.

Re-render it with `python render_3as_maths.py` after installing `requirements-video.txt`.

## PIXO — 8-bit × low-poly animated short

`8bit-lowpoly/output/pixo-8bit-lowpoly.mp4` is a 24-second, silent 720×1280 cartoon drawn entirely with code (Python + Pillow): PIXO, a cartridge-knight in a fox-ear hood, guards the Last Save Point — popping in for the title, introducing himself in a speech bubble, running and jumping a chasm to collect coins, thinking then slashing a pixel glitch-bug, and celebrating a Level Up at the save crystal. The character is authored on a small integer grid with a limited palette and flat triangular facets (8-bit crunch × low-poly shading), rendered at 180×320 and upscaled ×4 with nearest-neighbour; the same renderer produces the character sheet and the 20-pose sheet in `8bit-lowpoly/output/`.

See `8bit-lowpoly/CONCEPT.md` for the full concept bible (story, style rules, palette, character spec, pose library, shot list). Re-render with `python make_sheets.py` and `python render_8bit_lowpoly.py` inside `8bit-lowpoly/` after installing `requirements-video.txt`.

`8bit-lowpoly/output/pixo-level1-variations.mp4` is the playable, voiced sequel (86.7 s): a bigger PIXO runs a Mario-like side-scrolling level — platforms, a ? block, a chasm jump, stairs with −/+ flags, and a parabola valley whose vertex is the minimum — while an English voiceover explains the same derivative-variations lesson step by step, with word-by-word dynamic captions, a synthesized chiptune soundtrack, and coin/jump/power-up SFX (all generated in code by `8bit-lowpoly/soundtrack.py`; voice lines in `8bit-lowpoly/audio/vo/`). Re-render with `python render_pixo_level.py` inside `8bit-lowpoly/` (needs `numpy`, now in `requirements-video.txt`); see section 7 of `8bit-lowpoly/CONCEPT.md`.
