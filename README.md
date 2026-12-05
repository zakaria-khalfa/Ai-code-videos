# ai-code-videos

Explainers about how machines work, made by writing code, not by editing footage.
Every frame is drawn by Python, every word is synthesised, and the finished
vertical short is committed here next to the code that made it.

**▶ [`videos/how-a-train-works.mp4`](videos/how-a-train-works.mp4)** — 61.5 s,
1080×1920, 30 fps, narrated, captioned, 11 MB.

[![frame](videos/how-a-train-works-thumb.jpg)](videos/how-a-train-works.mp4)

---

## What is in here

```
engine/                 the film-making kit (pure Python + Pillow + numpy + ffmpeg)
  core.py               canvas, camera, easing, paths — the drawing primitives
  look.py               background plate, grain, captions, labels, callouts
  glb.py                scene graph + a real glTF 2.0 (.glb) writer
  models.py             the train, in metres: wheels, bogies, prime mover, track
  raster.py             software renderer: numpy z-buffer, flat shading, fog
  stage.py              cameras, the painted ground, labels pinned to 3D points
  scenes3d.py           the seven shots, staged in 3D and finished in 2D type
  parts.py              the 2D parts (kept for the insets and diagrams)
  scenes.py             the first, all-2D cut of the seven shots
  timeline.py           narration → shots → word times → caption cards
  audio.py              effects synthesis, mix, loudness master
  render.py             frame loop (2 workers), ffmpeg encode
  checks.py             container, loudness and frame checks on the output
  subs.py               SRT / VTT
  export.py             writes models/train.glb and re-parses it to prove it
make.py                 one command: model → sound → frames → encode → checks
episodes/
  how-a-train-works/
    short.json          the script: lines, shots, facts, labels, effects
    story.md            beats, sources, and what the film simplifies
    audio/vo01..10.wav  the ten narration takes
    models/train.glb    the same train the film renders, as an openable model
videos/
  how-a-train-works.mp4        the finished short
  how-a-train-works.srt/.vtt   captions timed to the voice
  how-a-train-works-thumb.jpg  thumbnail (a frame from the hook)
  how-a-train-works-post.json  title, description, hashtags, facts, cue sheet
  how-a-train-works.checks.json  what the checks measured on the final file
```

## Run it

Needs Python 3.11+ and ffmpeg (bundled via `imageio-ffmpeg`, no system install).

```bash
python3 -m venv .venv && .venv/bin/pip install numpy pillow imageio-ffmpeg

.venv/bin/python make.py episodes/how-a-train-works              # full build, ~18 min on 2 cores
.venv/bin/python make.py episodes/how-a-train-works --skip-render  # re-mix + re-encode only
.venv/bin/python make.py episodes/how-a-train-works --still 27 40 # single frames for review
```

The render is 1848 frames at 1080×1920 supersampled 2× (2160×3840, downsampled to
1080×1920 with Lanczos). Each frame is rasterised in software — a numpy z-buffer
over ~6k to 10k triangles — at roughly 1.7 frames a second per worker on two cores.

The model on its own:

```bash
.venv/bin/python -m engine.export episodes/how-a-train-works   # writes + verifies train.glb
```

## How a shot gets made

1. **Script** — `short.json` holds one idea per shot, the lines, the facts each
   line cites, the on-screen labels and the effects. Lines are written to be
   heard and read at once; they are also the captions.
2. **Voice** — one take per line into `audio/`. Nothing is hand-timed after this:
   the takes are silence-trimmed and measured.
3. **Timeline** — shot length = lead-in + spoken takes + breaths + tail. Words are
   spread across each take by syllable weight, so `k.word("v01", "never")` returns
   the moment the narrator says "never" and the red cross lands on that frame.
4. **Model** — the locomotive, its bogies, wheelsets and track are built as a
   scene graph in metres (`models.py`): wheels are surfaces of revolution with a
   1:20 tread and a flange, the prime mover is a crankcase with twelve power
   assemblies, a generator and a shaft, the bogie carries axleboxes, a traction
   motor and brake shoes. `set_speed()` sets the wheel rotation rate from the
   ground speed, so the wheels in the `.glb` and the wheels in the film turn at
   the speed the narrator is describing.
5. **Picture** — each shot is a function that stages that scene at time `st`:
   camera on a dolly, ground painted from the horizon, then a z-buffered render
   (`raster.py`) with key, fill and rim lights and distance fog, then the 2D type
   layer on top — hook cards, pinned labels with leader lines, captions. Shots
   that need to see inside the machine hide the body and keep the running gear.
6. **Sound** — effects are synthesised under the voice, mixed, then mastered to
   −14 LUFS / −1 dBTP.
7. **Checks** — the finished MP4 is probed: duration against the plan, resolution,
   frame rate, sampled frame luminance (no black frames), caption placement, and
   integrated loudness measured on the encoded file, not on the mix.

## On the skill this follows

The brief was to use
[`goinsidemachines/blender-shorts-agent`](https://github.com/goinsidemachines/blender-shorts-agent).
Its method is what this repo copies: hook in the first three seconds, one idea per
beat, the picture landing on the spoken word, captions that carry the story muted,
no music, checks on the output rather than on the intention, and callouts that
name the part the narrator is naming.

Its *renderer* — Blender 4.5+, EEVEE, a GPU — is not available in this environment
(no Blender, no GPU, 2 cores), so the skill is **mimicked** rather than installed:

* **Model in code, export a real asset.** The train is geometry, not artwork, and
  it leaves the repo as `episodes/how-a-train-works/models/train.glb` — glTF 2.0,
  301 meshes, PBR materials, a node hierarchy, and a baked rotation track so the
  wheels spin in any viewer. `make.py` writes it and re-parses it every build.
* **Animate against the words.** The same scene graph is drawn by a software
  rasteriser, so what the film shows and what the `.glb` contains cannot drift
  apart. Camera moves, the wheel rotation rate and the track scroll are driven by
  the shot clock; labels are pinned to 3D points with `raster.project`.
* **Two languages on top of each other.** The 3D gives the machine; the existing
  2D layer still supplies the typography, the insets and the amber callouts, so
  the film keeps one look from the hook card to the last frame.

The Instagram side is the second skill: `/ig-reel` for the shape (hook on screen
at frame 1, ≤6 words a card, one idea a beat, a frame change on every beat, payoff
before the ask), `/ig-caption` for the post (125-character first line, one ask, no
links, five hashtags) and `/ig-human` for the voice. Safe zones are respected —
nothing above y=230 or below y=1440, the right 230 px kept clear — which is why the
shot label sits at y=268 and the captions are a 615 px measure on y=1360 instead of
hugging the edges. `checks.caption_layout` now fails the build if a caption block
leaves that box.
