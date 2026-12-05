# What each skill repo changed in this film

`skills/` holds eleven repos, cloned at the pinned commits in
[`sources.json`](../skills/sources.json) and trimmed of their media, demos and
git history (46 MB instead of 1.2 GB). This file is the ledger: what each one
is, what was taken from it, where it landed in the engine, and what could not
run here.

The rule for the ledger: nothing is listed as "used" unless a line of code, a
number or a check in this repository came from it.

---

## 1. `video-motion-craft` — vibegameengine

Motion rules for code-built motion graphics: `SKILL.md` (twelve non-negotiables),
`references/motion-laws.md` (R1–R6, Q1–Q10, T1–T5), `references/review-checklist.md`,
`references/shot-vocabulary.md`.

| Rule (source) | What it changed |
|---|---|
| Five-layer stack: mesh → assets → type → **grade** → grain + vignette (R2) | Added the missing layer: `engine/look.py:grade()`, a three-channel LUT (S-curve, cool shadows, warm highs, lifted toe) applied to the finished composite in `engine/render.py:draw_frame` **after** the type and **before** the grain plate. The plate already carried the vignette. |
| Entrances animate 2–3 properties, 10–18 frames (R3) | `engine/scenes3d.py:hookcard()` now rides alpha **and** a 30 px rise **and** a 0.94→1.0 scale over 9 frames; the three hook cards got real in-times (`0.30 / 0.24 / 0.26 s`) instead of appearing on frame one. |
| Aux type ≥32 px at 1080 wide, captions ≥56 px ≥5.2 % of height (T1, V7) | Pin labels 21 → **32 px** (`stage.pin`), kickers 21 → 26, callout tags 22 → 30, hook card 78 → 86 with an auto-fit so the longest line never touches the edge. Captions stay at 56 px, 5.8 % of height. |
| Text lives in the middle ~75 % and never in the caption band (V7) | `stage.pin()` clamps every label into x 44…1036 and above `CAP_BAND` (1250), and gives it a 0.11 × size stroke so it reads over steel. |
| Nothing may move on a linear curve; always clamp both ends (R1) | Already true (`ease_io`); the new `stage.dolly(..., settle=)` keeps it true while adding the stop. |
| At least three moments of stillness (D5) | `stage.dolly()` travel is now compressed into the first 86 % of a shot, so every shot ends with the camera **stopped** instead of asymptotically creeping. |

## 2. `video-shotcraft` — Vincentwei1021

152 shot-recipe cards with parameters, plus `references/final-review.md` and
`references/aesthetic-rules.md`.

Read and applied: `shots/camera/crash-zoom-punch.md` (anticipation pull-back
before a fast push, 6–11 frame action, the difference between a bounce and a
stop) and `shots/camera/graze-face-tour.md` (graze a surface, shallow depth; the
shadow is what sells a floating element). Both were used to judge the s01 hard
cut onto the wheels and to decide that a crash zoom is wrong here: the film is a
slow documentary, and a 6-frame punch would fight every other shot.

Adopted from the cards' own parameters: **the hold after the move** (a "后 hold
≥45f" is required before a fast action in their grammar — the same instinct as
the settle above) and their check that a shot must not end the way the previous
one did.

## 3. `onetake` — feitangyuan

"Motion films that never cut": one composition, a move library, a sound palette,
and an **oracle** that scores rhythm and carry before a human watches.

This repo supplied the film's objective gate. `skills/onetake/scripts/verify_promo.py`
was run against the render (it needs `ffprobe`; see `skills/_bin/ffprobe` below):

```
PASS  cadence   shot lengths [5.82,4.91,13.28,12.22,10.1,6.73,8.52]  CV 0.34 (need >= 0.25)
FAIL  rest      still 0.129  longest quiet 2.67 s        <- was the worst leg
FAIL  audio     peak 0.0 dBFS  clipped 639  quiet 0.085   <- a real defect
```

Both failures were acted on. `rest`: the camera settle above — and the second
run of the oracle is the interesting one, because it got **worse** (0.129 →
0.108) while the camera got better. The frames only ever counted as "still"
because the camera was still creeping at the end of a shot; once it actually
stops, the wheels are what is moving. That is the leg this film leaves failing
and explains, rather than fixes. `audio`: see §6/§7 — 639 clipped samples is
audible distortion on a phone speaker, and it came from `finalize()` pushing
loudnorm's output up with no ceiling. After the fix the same leg reports
`clipped 0` and `quiet 0.153`, and still fails on one sub-condition: it wants a
**decoded** peak ≤ −3 dBFS, and a −1 dBTP master decodes to −2.2 dBFS. Both bars
cannot be met at this density without dropping the master to −16.5 LUFS; the
platform contract (−1 dBTP) won. Also taken
from `references/rhythm.md`: "kill any flourish that is not the machine's own
behaviour" (the only decorative motion left is the gauge needle and the fans,
which are the machine's own), and "a camera that chases must also stop".

## 4. `lemo-opuscar` — Lemomo

99 code-film styles, each a `STYLE.md` (materials, colour logic, camera
grammar, sound palette, pitfalls). This film's look is a style of the same kind
("blueprint dusk"), so the closest published one — `styles/blueprint/STYLE.md` —
was used as a checklist:

- **Camera grammar**: "track along a path of force" is this film's spine
  (engine → shaft → generator → cable → motor → axle); "keep storytelling shots
  close, full-sheet wides are rare" — the two wides are the opening and the
  closing shot, everything else is close.
- **Transitions**: "cuts on downbeats; no dissolves" — the film has hard cuts
  only, which is why the 30 % energy band at each cut reads as a cut.
- **Mix**: "music ducks well under voice (~0.36 ×), foley by half" — the new
  sidechain bus in `engine/audio.py:build_mix` ducks the beds to 0.22 × under
  the voice (0.38 s release), a little deeper than their number.
- **Subtitles**: "hold ≥ max(1.8 s, speech + 0.6 s), wrap ~880 px". Measured
  against every card in the cut: 38 cards, mean **1.55 s**, longest 2.65 s,
  shortest **0.79 s** (3 words). This is the one rule the film knowingly
  breaks — a card here is a karaoke chunk with the spoken word highlighted, not
  a note on a drawing, and the voice sets the pace. Written down as a deviation
  rather than quietly ignored: a slower read would need 4-word cards and 38 →
  ~48 cards, which re-times every frame.
- **One non-hue colour used sparingly** — the amber accent is the film's one
  non-blue, as their red stamp is theirs.

## 5. `claude-animation-skills` — artemnovitckii

Eleven animation presets (`kurzgesagt`, `dan-koe`, `low-poly`, `zach-3d-films`,
`stick-figure`, …) built on a small spec-JSON → mp4 kit. The flat-vector presets
are the opposite of what this film needed, but `skills/low-poly/SKILL.md` is the
closest published description of the look this renderer actually produces —
flat-shaded, faceted, a few boxes and cylinders, one warm key:

- Adopted: **"a wide lens close to the subject"** and **"few boxes, cones and
  cylinders, flat warm lighting"**. The second is what the 3D engine already
  does; the first is recorded as the biggest remaining look note (`fov` 30–40
  today, 45–55 would give the machine more dimension).
- Adopted as a gate: **"check the sheet: the subject and the captions sit
  inside the frame"** — that is what caught the locomotive's nose crossing the
  left edge in the hook, which was then fixed by pulling the end pose back
  (`scenes3d.s01_hook`, eye −29 → −30.6, fov 38 → 38.5).

## 6. `ffmpeg-skill` (kajisho5) — 41 scripts, one task each

The delivery audit. `scripts/check.py <file> --platform reels` runs twelve rows
against the platform contract; run on the previous cut it failed one:

```
FAIL  true peak   3.5 dBTP   expected <= -1 dBTP
WARN  subtitles   none       expected >= 1 language-tagged subtitle track
```

Both are now fixed in the pipeline (`engine/audio.py:finalize` — compressor, a
15 kHz lowpass and a −4.4 dBFS limiter, see §3; and `make.py` muxes the SRT as a
language-tagged `mov_text` track). `scripts/look.py` is used to make the review
sheet, and the skill's report format is the shape of the delivery note at the
end of the README.

## 7. `ffmpeg-skill` (mastro) — `fftools.py`

A second, independent ffmpeg wrapper (`scripts/fftools.py`), used in
`tools/publish.py` for `info` on the cross-post exports: the numbers two
different wrappers read off the same file have to agree, and when they do not,
the shim is wrong rather than the file.

Its `cut` + `merge` pair was tried for the teaser first and **failed honestly**:
`cut` is `-c copy`, a copy-cut keeps the source's start timestamps (segment two
began at 5.833 s), and the concatenated file came out as what ffmpeg itself
calls "unspecified pixel format, 1.84 fps". The teaser is therefore joined in
one filter graph (`trim`/`atrim` + `concat`), which produced 14.47 s at a true
30 fps and 436 frames. The failure is the reason that note exists.

## 8. `hyperframes` — heygen-com

The HTML/code → motion-graphics product (`skills/hyperframes`,
`reverse-any-video`, `style-sampling`, `media-use`, `slideshow`, `figma`, …).
Its renderer is a cloud/Chromium product and its style templates and reverse
mode are paid Pro features, so the **contracts** were used, not the runtime:

- The layer contract (composition → components → assets → grade → grain) is the
  same five-layer stack as §1; it is what made the missing grade layer obvious.
- `media-use`: "never draw a logo by hand, resolve the real mark" — this film
  has no logo, no stock footage, no borrowed media, so the rule is satisfied by
  construction: every pixel is generated by `engine/` from `models/train.glb`.
- `reverse-any-video`: "write times as frame ÷ fps rounded down — 2.767 at 30 fps
  lands a frame late." Checked against this timeline: shot starts (5.82, 10.73,
  24.01 …) are **not** frame-aligned, so a cut can land up to one frame off its
  intended word. Left as is and written down: at 30 fps a one-frame offset is
  inaudible and invisible, and this film sets the clock rather than matching an
  original frame for frame.
- `hyperframes-community-skills/skills/camera-3d-captions` was read and is not
  applicable: it needs a talking head and a person matte.

## 9. `creative-writing-skills` — haowjy

`skills/writing-principles`, `creative-writing-craft`, `story-review`,
`reader-sim`. Used to rewrite the narration pass and the post copy: one idea per
sentence, concrete nouns, no "as you can see", no triple-adjective openings.
The script's fact sheet (`episodes/how-a-train-works/short.json:facts`) is what
keeps the copy honest — every claim in the voiceover is traceable to an entry
there, which is `story-review`'s first rule.

## 10. `youtube-agent-skill` — Jakeschincariol

`skills/yt-package/title.py` lints a title and thumbnail **as one pairing**.
The first pairing this film shipped scored 76/100:

```
x  no-number     no number, date or name
x  duplicate      thumbnail repeats the title on engine
```

Fixed by using the film's own figure and moving the promise to the cover:

```
"How 100 wagons move on one engine"  +  cover: "WHEELS DON'T PULL"
33 chars, mobile-safe · 100/100
```

The cover itself is `tools/thumb.py`: the shot redrawn without the chrome layer
(`Ctx(poster=True)`), a scrim, and the three words — not a frame grab, because a
frame grab carries a subtitle and a shot label.

## 11. `instagram-agent-skill` — Jakeschincariol

The reel's own gate, used before the picture existed: `ig-reel/hookscore.py`
scored the hook 61.2 ("One engine. A hundred wagons. And the engine never
touches a wheel.") and `ig-caption/caption.py` lints the first line, the
hashtags and the search terms (VERDICT READY — first line under 125 characters,
every keyword phrase present verbatim).

## Extras cloned with them

- `blender-shorts-agent` (goinsidemachines) — needs Blender 4.5, cannot run
  here, but its `skills/make-short/playbook/craft-short-form.md` is the closest
  published spec for this exact genre, and the film is now measured against it:
  captions 61–73 % down the frame (ours: 67–72 %), ≤32 characters a card (ours
  ≤30), the core mechanism gets the most time (ours: 41 % of the runtime), a
  shot runs about as long as its line plus a breath (ours: speech + 8–16 %).
  Its "look at every still yourself, hunt for the subject cut off" is the check
  that fixed the hook framing.

---

## What could not run, and why

| Thing | Why | What was used instead |
|---|---|---|
| Remotion / HyperFrames renderers (video-shotcraft, video-motion-craft, hyperframes) | need Chromium; `libnspr4` is missing and `@sparticuz/chromium` cannot install here | their rule sets, as above |
| HyperFrames style templates, `reverse-any-video` | paid Pro features, server-checked | the method and the contracts |
| lemo-opuscar style demos | WebGL demos, 104 MB of styles, trimmed | `styles/blueprint/STYLE.md` as a checklist |
| claude-animation-skills kit | needs Node + GSAP + headless Chrome | the look rules |
| blender-shorts-agent | needs Blender 4.5+ | its craft playbook |
| `ffprobe` (not shipped in this sandbox) | only the ffmpeg binary is available | `skills/_bin/ffprobe`, a ~150-line stand-in that parses ffmpeg's `-i` banner and answers the json/csv probe queries the skill scripts make. It is local, deterministic and used by every audit above. |
