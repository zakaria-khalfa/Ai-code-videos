# PS2 Hero — Character & Model Viewer

A PS2-era style 3D character built entirely with **bpy (Blender as a Python library)**,
exported to glTF, plus a **Three.js model viewer** with a low-res/dithered post pipeline
that mimics 6th-generation console rendering.

Built from the four reference images (character quad-sheet, armature screenshot,
two world renders) using the workflows of these repos as skill references:

| Repo | Used for |
| --- | --- |
| [emalorenzo/three-agent-skills](https://github.com/emalorenzo/three-agent-skills) | Three.js / R3F best practices for the viewer (render loop, disposal, instancing, texture filtering) |
| [majiayu000/claude-skill-registry](https://github.com/majiayu000/claude-skill-registry) | `creative/3d-modeling` skill (polycount discipline, validation checklist) |
| [Andrew1326/dominations](https://github.com/Andrew1326/dominations) | Blender unit pipeline: rig conventions, baked-IK animation, preview rendering |
| [DavinciDreams/Agent-Team-Plugins](https://github.com/DavinciDreams/Agent-Team-Plugins) | Agent-team scaffolding structure |

## The character

- **PS2_Rig** — 35-bone armature: deform chain (root/hips/spine/chest/neck/head/jaw,
  shoulders/arms/hands, thighs/shins/feet/toes) plus control bones (`CTRL_*`),
  IK targets (`IK_foot.*`, `IK_hand.*`) and pole targets (`Pole_knee.*`, `Pole_elbow.*`).
- **Skin**: automatic weights, multi-influence on 1507/2451 verts, 21 deform joints used.
- **Geometry**: 3116 triangles across 10 primitives (head/hair, torso+jersey, arms,
  pants, shoes, eyes/mouth, earphone wire…) with a painted 128² texture atlas —
  green/white striped jersey with white shoulder stripes, dark track pants with side
  stripe, grey sneakers, curly dark hair, wired earphones.
- **Animations**: `Idle` (breathing + subtle sway), `Walk` (foot/leg IK solved in
  Python and **baked into per-bone TRS keyframes** — knee bends up to 47°, hands/feet
  swing ±0.14 m), and `Talk` (96-frame conversational loop: head/neck gestures plus
  jaw "syllables" that drop the mouth verts for lip movement). glTF carries no
  constraints; everything is baked, so it plays anywhere.

## Repository layout

```
blender/
  build_character.py      # entry point: scene → rig → skin → animation → GLB
  render_previews.py      # Cycles headless renders (model sheet + rig view)
  lib/                    # geometry, materials, character parts, rig + IK bake
assets/
  character.blend         # source Blender file
  character.glb           # exported skinned model (Idle + Walk + Talk)
  talking-head.mp4        # rendered talking-head video (see below)
  previews/               # model_viewer.png, rig_view.png
viewer/                   # Vite + Three.js app
  src/main.js             # modes (4-WAY / 360 / WORLD), UI, render loop
  src/ps2.js              # low-res render target + nearest upscale + Bayer dither
  src/character.js        # GLB load, mixer, bone/joint overlay, control-shape widgets
  src/world.js            # PS2 forest-ruins scene (arches, chest, pedestal, fog)
```

## Running the viewer

```bash
cd viewer
npm install
npm run dev        # http://localhost:5173
npm run build      # production bundle in viewer/dist
```

### Controls

- **QUAD** — four-panel model sheet (FRONT / LEFT / RIGHT / BACK) like the reference render
- **360** — orbiting turntable (drag to rotate)
- **WORLD** — the character walks a path through mossy ruins (Idle is locked to Walk)
- **IDLE / WALK** — animation selector (4-WAY & 360 modes)
- **BONES** — skeleton overlay: deform bones (yellow), joints, IK/pole lines (blue)
- **WIRE** — wireframe pass over the shaded mesh

The post pipeline renders at ~1/2.5 resolution (e.g. 640×360) and upscales with
nearest sampling + a 4×4 Bayer dither quantized to 32 levels per channel —
the banding signature of PS2-era output. Stats report live FPS and the internal
resolution. Debug params: `?raw=1` (bypass post), `?only=N` (single quad panel).

## Talking-head video

`assets/talking-head.mp4` (1280×720, ~9 s, H.264) is a rendered talking-head
shot of the character in the ruins environment. It is captured straight from
the viewer:

```bash
# open the cinematic mode (HUD hidden, fixed close-up framing, Talk clip)
#   http://localhost:5173/?talk=1
# record with headless Chromium (playwright recordVideo), then encode:
ffmpeg -ss 1.57 -i page.webm -t 10 -c:v libx264 -crf 20 -pix_fmt yuv420p \
       -movflags +faststart assets/talking-head.mp4
```

`?talk=1` enters world mode with the rig overlay off, a 36 mm lens drifting
slowly around head height, and the character standing by the glowing pedestal.

## Rebuilding the asset

Requires Blender's Python module (tested with `bpy` 5.0 on Python 3.11):

```bash
export LD_LIBRARY_PATH=$PWD/.libs:$LD_LIBRARY_PATH   # X/GL stubs for headless bpy
.venv/bin/python blender/build_character.py         # → assets/character.glb
.venv/bin/python blender/render_previews.py         # → assets/previews/*.png
```

## Verification performed

- **Pre-export validation** (per the 3d-modeling skill's `validations.md`):
  applied transforms, recalculated normals, n-gons triangulated, power-of-two
  textures, asset naming — the build fails loudly if any check fails.
- glTF decoded and audited: 35 joints, all animation channels per clip
  (every bone × TRS), knee/foot/hip ranges match the intended walk cycle,
  `Talk` clip carries jaw location keys.
- Headless Chromium smoke test of every mode: 4-WAY panels, 360 turntable,
  WORLD scene, bone/wire overlays, portrait layout, `?talk=1` shot —
  zero console errors.
- Production build succeeds (Three.js chunk-size warning is expected).
