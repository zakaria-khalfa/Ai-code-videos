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

Re-render the original cut with `python render_3as_maths.py` after installing `requirements-video.txt`.

`3as-derivative-variations-reference-cut.mp4` is the redesigned 37.9-second, silent 1080×1920, 30 fps lesson. It preserves the original mathematics and sequence while applying the French reference's persistent progress header, blue section badges, orange lesson pill, rounded information cards, staggered entrances, aligned sign/variation tables, an accurate labeled parabola, and a high-contrast navy conclusion card. Render it with `python render_3as_maths_reference_cut.py` using the same dependencies.

The comparative frame study and contact sheets are in `reference-analysis/`; the complete 30 fps JPEG frame extraction for both supplied references is archived in `reference-frames-30fps.zip`.
