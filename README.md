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
  parts.py              the machines: wheels, bogies, locomotives, track, brakes
  scenes.py             the seven shots, drawn from measured word timings
  timeline.py           narration → shots → word times → caption cards
  audio.py              effects synthesis, mix, loudness master
  render.py             frame loop (2 workers), ffmpeg encode
  checks.py             container, loudness and frame checks on the output
  subs.py               SRT / VTT
make.py                 one command: sound → frames → encode → side-cars → checks
episodes/
  how-a-train-works/
    short.json          the script: lines, shots, facts, labels, effects
    story.md            beats, sources, and what the film simplifies
    audio/vo01..10.wav  the ten narration takes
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

.venv/bin/python make.py episodes/how-a-train-works              # full build, ~4 min on 2 cores
.venv/bin/python make.py episodes/how-a-train-works --skip-render  # re-mix + re-encode only
.venv/bin/python make.py episodes/how-a-train-works --still 27 40 # single frames for review
```

The render is 1846 frames at 1080×1920 supersampled 2× (2160×3840, downsampled to
1080×1920 with Lanczos), about 10 fps per worker on two cores.

## How a shot gets made

1. **Script** — `short.json` holds one idea per shot, the lines, the facts each
   line cites, the on-screen labels and the effects. Lines are written to be
   heard and read at once; they are also the captions.
2. **Voice** — one take per line into `audio/`. Nothing is hand-timed after this:
   the takes are silence-trimmed and measured.
3. **Timeline** — shot length = lead-in + spoken takes + breaths + tail. Words are
   spread across each take by syllable weight, so `k.word("v01", "never")` returns
   the moment the narrator says "never" and the red cross lands on that frame.
4. **Picture** — each shot is a function that draws itself at time `st`: the
   locomotive cutaway, the generator spinning up, the bogie with its motor and
   pinion, the wheel on the rail, the coned tread on a curve, the air brake, the
   dusk pull-back.
5. **Sound** — effects are synthesised under the voice, mixed, then mastered to
   −14 LUFS / −1 dBTP.
6. **Checks** — the finished MP4 is probed: duration against the plan, resolution,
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
(no Blender, no GPU, 2 cores), so the picture is generated here by a small
motion-graphics engine that draws the same ideas in 2D schematics. The story
schema, the timing model and the check-the-output discipline are unchanged, and
`scenes.py` is the one file you would throw away if you rebuilt this on Blender.
