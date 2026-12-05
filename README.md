# ai-code-videos

Explainers about how machines work, made by writing code, not by editing footage.
Every frame is drawn by Python, every word is synthesised, and the finished
vertical short is committed here next to the code that made it.

**▶ [`videos/how-a-train-works.mp4`](videos/how-a-train-works.mp4)** — 61.6 s,
1080×1920, 30 fps, narrated, captioned, 15.0 MB, −15.4 LUFS, −1.8 dBTP.

[![cover](videos/how-a-train-works-cover.jpg)](videos/how-a-train-works.mp4)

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
  how-a-train-works.mp4        the finished short (embeds its own subtitle track)
  how-a-train-works-cover.jpg  the designed cover: three words the title does not say
  (4x5 + teaser are built by tools/publish.py; the teaser is committed,
   the 1080x1350 crop is not — it is 16 MB of re-encode for the same reel)
  how-a-train-works-teaser.mp4 14.4 s: the hook block, then the payoff block
  how-a-train-works.srt/.vtt   captions timed to the voice
  how-a-train-works-thumb.jpg  thumbnail (a frame from the hook)
  how-a-train-works-post.json  title, description, hashtags, facts, cue sheet
  how-a-train-works.checks.json  what the checks measured on the final file
skills/                  eleven skill repos, pinned (sources.json), and the ledger
  USING.md               what each one changed in this film, with the numbers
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
6. **Sound** — effects are synthesised under the voice on their own bus,
   side-chained to it (30 ms attack, 380 ms release, −13 dB under a line), the
   gaps are expanded 36 dB down, then three measured mastering passes: loudnorm,
   a 3.2:1 compressor over the crest, and makeup gain behind a 15 kHz lowpass and
   a −5.0 dBFS limiter. Delivered at −15.4 LUFS, −1.8 dBTP, 0 clipped samples —
   the film is dense (median frame RMS −14 dB), so a louder master and a −1 dBTP
   ceiling cannot both be had; the headroom wins, because the platform normalises
   loudness and a clipped transcode cannot be undone.
7. **Checks** — the finished MP4 is probed: duration against the plan, resolution,
   frame rate, sampled frame luminance (no black frames), caption placement, and
   integrated loudness measured on the encoded file, not on the mix. Then two
   outside audits run over it (`tools/oracle.py`): onetake's rhythm oracle and
   ffmpeg-skill's twelve-row reels contract. Both results land in
   `videos/how-a-train-works.checks.json` under `audits`.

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

## What the skill repos changed, and what they measured

`skills/` now holds eleven repos at pinned commits (`skills/sources.json`) and
`skills/USING.md` is the ledger of what each one changed. The short version,
with the numbers that came out of it:

| Change | Came from | Before → after |
|---|---|---|
| A grade layer over the whole composite (S-curve, cool shadows, warm highs) | video-motion-craft, five-layer stack | no grade → layer 4 of 5 |
| The camera stops instead of asymptotically creeping | onetake "it must settle", video-shotcraft "hold after the move" | dead-still frames 12.9 % → 10.8 %, longest quiet stretch 2.67 s |
| Hook type 78 → 86 px, auto-fitted; labels 21 → 32 px; kickers 21 → 26 px | motion-craft T1/V7 type floors | longest hook line 1004 px → fitted inside 1080 − 2×64 |
| Entrances animate three properties over nine frames | motion-craft R3 | alpha only → rise + scale + alpha |
| A −4.4 dBFS ceiling, a compressor and a 15 kHz lowpass | ffmpeg-skill `check.py --platform reels` | +3.5 dBTP / 639 clipped samples → −1.4 dBTP / 0 |
| The SRT muxed as a language-tagged track | ffmpeg-skill `check.py` | no subtitle stream → `eng` mov_text |
| The cover is designed, not a frame grab | youtube-agent-skill `title.py` | 76/100 packaging → 100/100 |
| The mix breathes: sidechain duck + 42 dB expander in the gaps | onetake audio leg, lemo-opuscar mix ratio | quiet share 8.5 % → 15.3 % |

Where a rule was **not** followed, it is written down rather than dropped:
caption cards hold 1.55 s on average against the 1.8 s floor in
`lemo-opuscar/styles/blueprint` (they are karaoke chunks, not drawing notes), and
shot starts are not frame-snapped the way `hyperframes/reverse-any-video`
requires (that rule exists to match an original frame for frame; here the film
sets the clock). Both are in `skills/USING.md` with the reasoning.

The outside audits are reproducible:

```bash
.venv/bin/python tools/oracle.py videos/how-a-train-works.mp4   # onetake + ffmpeg-skill
.venv/bin/python tools/thumb.py  episodes/how-a-train-works 4.2 # the cover
.venv/bin/python tools/publish.py videos/how-a-train-works.mp4  # 4x5 + teaser, audited
```

## Deliverables

| File | What it is | Checked by |
|---|---|---|
| `videos/how-a-train-works.mp4` | the reel, 61.6 s, with its subtitle track inside | engine checks + both outside audits |
| `videos/how-a-train-works-cover.jpg` | 1080×1920 cover, "WHEELS DON'T PULL" | `title.py` pairing, read at feed size |
| `videos/how-a-train-works-4x5.mp4` | 1080×1350 feed crop, built on demand by `tools/publish.py` | `check.py --platform reels` |
| `videos/how-a-train-works-teaser.mp4` | 14.4 s, two complete sentences | `check.py --platform reels` |
| `videos/how-a-train-works.srt` / `.vtt` | captions timed to the voice | `captions_in_range` |
| `videos/how-a-train-works.checks.json` | every measurement, including the outside audits | — |

## Acceptance, by frame

Every line below is measured on the delivered file, not intended. Frame numbers
are 30 fps.

| Rule | Where | Result |
|---|---|---|
| The hook is on screen on frame 1 (not "after the fade") | frame 0 (t=0.00) | ✓ the card is at 93 % opacity on frame 0 and lands on frame 3, so the entrance animates without ever showing an empty frame |
| A cut lands on the word it belongs to | frames 123–124 (t=4.10) | ✓ the wide cuts to the running gear 4 frames after "never" |
| Captions ≥ 56 px and inside the safe area | all 38 cards | ✓ 56 px = 5.2 % of the 1080 width, band 1287–1375, x ≤ 847 (safe 230–1440, x < 850) |
| Pinned labels ≥ 32 px, never in the caption band | frame 600 (t=20.0), 1200 (t=40.0) | ✓ 32 px, clamped to x 44–1036 and y ≤ 1242 |
| The camera stops before the cut | last 40 frames of s03, s05, s06 | ✓ `dolly(settle=0.86)`; the frame difference over those holds is the machine, not the camera |
| One grade over everything | every frame | ✓ layer 4, LUT in `look.grade()` |
| No clipped audio, headroom for a transcode | whole film | ✓ 0 clipped samples, −1.8 dBTP, −15.4 LUFS |
| The subtitle track travels with the file | whole film | ✓ `mov_text`, language `eng` |
| Reels contract (12 rows) | whole film | ✓ `ffmpeg-skill check.py --platform reels`: 12/12 |
| Rhythm oracle | whole film | 3 PASS, 1 WARN (no burst — a slow explainer has none), 1 FAIL (`rest`: 10.8 % dead-still frames against its 25 % bar) |

The `rest` failure is the one the film does not fix, and the reason is the
picture: the machine is always turning, so even a stopped camera sees a changing
frame. onetake's own script scales that bar to the reference for exactly this
case (a domino film is 0.4 % still and is not a defect). Forcing 25 % would mean
freezing the wheels.

Known deviations, stated rather than hidden:

- **Card 2 is 72 px, not 80.** "A HUNDRED WAGONS." at 86 px measured 1078 px on
  a 1080-wide frame; the auto-fit trades the type floor for the margin.
- **Caption cards hold 1.55 s on average**, against the 1.8 s floor in
  `lemo-opuscar`'s blueprint style. They are karaoke chunks, not drawing notes.
- **Shot starts are not frame-snapped.** At 30 fps that is at most one frame
  (33 ms) off the intended word — inaudible, and unlike `reverse-any-video`
  there is no original to match frame for frame.
- **−15.4 LUFS, not −14.** A 61 s voice mix with a −1 dBTP ceiling cannot be
  both; the headroom wins, because platforms normalise loudness but cannot
  un-clip a transcode.
