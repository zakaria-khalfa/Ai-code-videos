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
