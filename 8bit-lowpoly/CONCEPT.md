# PIXO — The Last Save Point

A 2D animated short in **8-bit × low-poly** style, drawn and animated **100% with code**
(Python + Pillow — no hand-drawn frames, no image assets).

![PIXO character sheet](output/pixo-character-sheet.png)

---

## 1. The concept

> Every game world runs on Save Points. When the last one flickers, the adventures die.
> **PIXO**, a tiny cartridge-knight, guards THE LAST SAVE POINT — a glowing crystal that
> keeps every world alive. When a glitch-bug attacks, PIXO runs, jumps, thinks, slashes,
> and saves the day… then presses START for the next episode.

PIXO is built to be a reusable **mascot/host** — for coding lessons, study reels, or a
mini-series — because every expression and action is a named pose in code
(`idle`, `wave`, `think`, `point`, `run`, `jump`, `slash`, `celebrate`…). Swap the
dialogue and you have a new episode.

**Format:** 24 s · 720×1280 (9:16 vertical) · 24 fps · silent H.264 MP4
**File:** `output/pixo-8bit-lowpoly.mp4`

---

## 2. The style: 8-bit × low-poly

Two retro languages fused, both enforced by the renderer — not by filters:

| Rule | 8-bit half | Low-poly half |
|---|---|---|
| Shapes | Authored on a small integer grid (20×34 front, 22×34 side), chunky pixels | Every surface split into flat triangles… |
| Colour | Limited palette (~20 colours, shared by the whole film) | …each facet a solid tone, darker on the shadow side |
| Edges | Stepped, snapped corners; no curves except stepped octagons | Hard facet borders, no gradients anywhere |
| Motion | Snappy pose-to-pose cycles (4-frame run), squash & stretch | Environment = layered triangle mountains/hills with parallax |
| Finish | Rendered tiny (180×320) and upscaled ×4 with NEAREST = fat pixels; faint scanlines | Faceted moon (16-gon), crystal rays, triangulated cape |

**Palette** (defined once in `pixo.py` → `PAL`):

| Role | Colours |
|---|---|
| Night sky | navy `#1B2340`, indigo bands, cream stars/moon |
| Hero | coral hood `#F2544A`, amber fringe `#FFB347`, gold scarf `#FFC93C`, teal tunic `#1FA8A0`, violet cape `#5C47A8` |
| World | grass `#4AC46E`, dirt `#96693F`, rock blues `#606CAA`/`#485470` |
| FX | save-crystal cyan `#6EE7FF`, coin gold `#FFD147`, heart pink `#FF5C7A` |

---

## 3. The character — PIXO

A chibi knight (big head ≈ 40 % of height) whose costume tells the story:

- **Fox-ear hood** (coral, faceted) — the silhouette you spot at thumbnail size.
- **Amber fringe** triangles, gold hood badge, pixel blush.
- **Gold scarf** — streams behind him when he runs (2-frame flutter).
- **Violet low-poly cape** — big flat triangles, flows opposite to motion.
- **Teal tunic** with a **game-cartridge emblem** on the chest (his brand mark) and
  the same cartridge as a **backpack** in side view.
- **Pixel sword** — two-tone blade, gold guard, teal pommel; sheathed on his back
  when travelling, drawn for the slash.
- Brown belt/boots, navy shorts. **Front view** for talking/presenting,
  **side view** (facing right) for travelling — one costume, two body plans.

Full turnaround: `output/pixo-character-sheet.png` · all moves: `output/pixo-pose-sheet.png`

### Pose library (`pixo.py`)

Front — `01 idle` · `02 wave` · `03 think` (fist on chin, “?”) · `04 point` · `05 present`
· `06 celebrate` · `07 sword` · `08 slash` · `09 jog` · `10 land` (squash) ·
`11 tired/sleep` · `12 dizzy`
Side — `13–16 run cycle A–D` · `17 jump` · `18 land` · `19 sprint-sword` · `20 walk/point`

Faces are mix-and-match parts: eyes (`open/blink/happy/dizzy/sleep`, plus look-direction),
mouth (`smile/open/grin/wow/flat/sad/sleep`), brows (`raised/flat/sad`), squash
(0.84 land → 1.09 jump-stretch). Poses are plain dicts, e.g.

```python
{"eyes": "open", "look": (0.55, -0.4), "mouth": "flat", "arms": "think", "squash": 0.98}
```

---

## 4. Shot list (the 24-second film)

| # | Time | Shot | What happens |
|---|---|---|---|
| 1 | 0.0–3.2 s | **Title** | PIXO pops in with an elastic squash, waves. “PIXO — THE LAST SAVE POINT” |
| 2 | 3.2–7.0 s | **Meet PIXO** | Front view, blinking/talking (mouth flaps), typewriter speech bubble, rising hearts, save crystal beside him |
| 3 | 7.0–12.5 s | **Adventure** | Side view: 4-frame run cycle + parallax mountains, dust puffs, **jump over the chasm**, collect 3 spinning coins (+10 popups, HUD counter), squash landing + dust burst |
| 4 | 12.5–16.5 s | **Think → Slash** | “?” → “!” → sword sweep with swoosh dashes; the pixel **glitch-bug shatters** into flying squares. “GLITCH DOWN!” |
| 5 | 16.5–20.5 s | **Level Up** | PIXO celebrates at the glowing save crystal, rotating low-poly rays, falling pixel confetti. “LEVEL UP! — GAME SAVED!” |
| 6 | 20.5–24.0 s | **End card** | Three PIXOs (idle / wave / sword) — “EPISODE 1 • COMING SOON” |

All particles (dust, confetti, hearts, shatter pieces) are computed analytically from
time, so any frame can be re-rendered exactly — handy for thumbnails:
`python render_8bit_lowpoly.py --preview` dumps key frames to `output/preview/`.

---

## 5. How it’s made

```
pixo.py                      PIXO renderer: grid, palette, front/side bodies, sword, FX bits
render_8bit_lowpoly.py       scene timeline above; 180x320 canvas -> x4 NEAREST -> 720x1280; ffmpeg pipe
make_sheets.py               character sheet + pose sheet PNGs (same renderer!)
output/
  pixo-8bit-lowpoly.mp4      the film (24s, 720x1280, 24fps, silent)
  pixo-character-sheet.png   front + side turnaround
  pixo-pose-sheet.png        20 poses
```

Render it yourself (deps: Pillow + imageio-ffmpeg, see `../requirements-video.txt`):

```sh
cd 8bit-lowpoly
python3 make_sheets.py                 # sheets
python3 render_8bit_lowpoly.py         # full video (~10 s)
python3 render_8bit_lowpoly.py --preview
```

**Make your own episode:** copy `render_8bit_lowpoly.py`, change the scene functions —
PIXO’s poses, the palette (`PAL`), dialogue strings and timings are all plain code.
Wider shots? Raise `LW/LH` and `SCALE`. New pose? Add arm/leg targets to
`FRONT_ARMS`/`FRONT_LEGS` in `pixo.py` and it appears in the pose sheet automatically.

---

## 6. Episode ideas (same mascot, new poses)

1. **“PIXO Learns to Code”** — think pose at a floating code board, `print("hello")` gag.
2. **“Boss: The Deadline”** — sprint-sword pose vs. a giant glitch-bug, level-up ending.
3. **Study reels** — present/point poses beside equation cards (fits this repo’s other videos).

---

## 7. Level 1 — the playable explainer (v2, with sound)

`output/pixo-level1-variations.mp4` — **86.7 s · 720×1280 · 24 fps · voice + chiptune + SFX**
(`render_pixo_level.py` + `soundtrack.py`, voice lines in `audio/vo/line0–5.mp3`).

PIXO now plays a **Mario-like side-scrolling level** (bigger sprite, u=3.9 ≈ 40 % of frame
height, camera locked, parallax peaks/hills/clouds) while explaining **the variations of
`f(x) = x² − 4x + 3`**, one step per zone — the timeline is built from the actual voice-clip
durations, so narration, gameplay and captions stay in sync:

| Zone | Voice line | Terrain gimmick | On screen |
|---|---|---|---|
| Title (front view) | intro | — | "PIXO · LEVEL 1 — VARIATIONS", PRESS START |
| 0 · intro run | intro cont. | flat ground, START sign, first coins | WORLD 1 chip + coin HUD |
| 1 · derive | "Step one…" | raised platforms to hop up | chip: `STEP 1 · DERIVE · f′(x)=2x−4` |
| 2 · zero | "Step two…" | coin arc, **? block** bonk, **chasm jump** | chip: `STEP 2 · ZERO · x=2` |
| 3 · sign | "Step three…" | stairs up → plateau → stairs down (**− flag**, **+ flag**) | chip: `STEP 3 · SIGN · −/+` |
| 4 · minimum | "Step four…" | **parabola valley** — ride down then up | chip: `STEP 4 · MIN f(2)=−1`, `MIN −1` label at the vertex |
| Finale (front view) | "Level complete!…" | save crystal, rotating rays, confetti | `LEVEL UP!` / `GAME SAVED!` |
| End card | (music outro) | three PIXOs | `LEVEL 2 · COMING SOON` |

**Dynamic captions:** a bottom caption bar shows the current line chunked into ≤8-word
pieces with **word-by-word gold highlighting** timed to the voice (chunk timings are
proportional to text length within each clip; operators are merged with their numbers,
e.g. `−4x`, `f(x)=`, so highlights land on whole math tokens).

**Sound (100 % synthesized in `soundtrack.py`, numpy):**
- Original chiptune loop — square-wave lead over a C–G–Am–F progression at 138 BPM,
  triangle bass, noise hats, sine kick — **ducked under the voice**.
- Retro SFX scheduled from gameplay events: coin pickup, jump sweep, landing thud,
  ?-block bump + coin, checkpoint arpeggios at each step, power-up + save ding at the finale.
- Voice lines are the `audio/vo/line*.mp3` recordings; swap them (same filenames) and
  the level re-times itself from their durations. `DISPLAY` texts in
  `render_pixo_level.py` are the caption/board wording.

Re-render: `python render_pixo_level.py` (needs `numpy` — added to
`../requirements-video.txt`) or `--preview` for stills in `output/preview2/`.
The mix WAV is its intermediate (`audio/mix.wav`, regenerated each run, not committed).
