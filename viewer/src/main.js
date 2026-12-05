/**
 * PS2 MODEL VIEWER — app entry.
 *
 * Modes:
 *   quad      four orthographic panels (FRONT / LEFT / RIGHT / BACK)
 *   turntable a single rotating 360 view
 *   world     the character walking through the misty ruins
 *
 * Follows emalorenzo/three-agent-skills rules: setAnimationLoop,
 * delta-time animation, dispose on teardown, InstancedMesh for repeats,
 * power-of-two textures, tight shadow bounds, nearest-filtered low-res
 * PS2 pipeline.
 */
import '@fontsource/press-start-2p';
import * as THREE from 'three';

import characterUrl from '../../assets/character.glb?url';
import { loadCharacter } from './character.js';
import { createPs2Post } from './ps2.js';
import { buildWorld } from './world.js';

// ------------------------------------------------------------------ state

const state = {
  mode: 'quad',            // 'quad' | 'turn' | 'world'
  anim: 'Idle',            // 'Idle' | 'Walk' | 'Talk'
  bones: false,
  wire: false,
  turnAngle: 0,            // user + auto azimuth for turntable / world
  worldAngle: 0,
  dragging: false,
  lastX: 0,
  talk: false,             // ?talk=1: cinematic talking-head shot
};

const canvas = document.getElementById('gl');
const loadingEl = document.getElementById('loading');
const loadBar = document.getElementById('load-bar');
const panelLabels = document.getElementById('panel-labels');
const viewTitle = document.getElementById('view-title');
const statsLeft = document.getElementById('stats-left');
const statsRight = document.getElementById('stats-right');
const statsEl = document.getElementById('stats');

// --------------------------------------------------------------- renderer

const renderer = new THREE.WebGLRenderer({
  canvas,
  antialias: false,          // PS2: no MSAA
  alpha: true,               // let the blueprint grid show through
  powerPreference: 'high-performance',
});
renderer.setPixelRatio(1);    // we own the resolution (low-res pipeline)
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;   // chunky console shadows
renderer.outputColorSpace = THREE.SRGBColorSpace;

const post = createPs2Post(renderer);

// -------------------------------------------------------------- scenes

const viewScene = new THREE.Scene();           // quad + turntable (transparent)
const hemi = new THREE.HemisphereLight(0xcfe0ff, 0x3a3428, 1.15);
viewScene.add(hemi);
const sun = new THREE.DirectionalLight(0xfff4e2, 3.0);
sun.position.set(4, 9, 6);
sun.castShadow = true;
sun.shadow.mapSize.set(1024, 1024);
sun.shadow.camera.left = -2;
sun.shadow.camera.right = 2;
sun.shadow.camera.top = 2.4;
sun.shadow.camera.bottom = -0.4;
sun.shadow.camera.near = 1;
sun.shadow.camera.far = 24;
sun.shadow.bias = -0.001;
viewScene.add(sun);
const fill = new THREE.DirectionalLight(0x9db8e0, 0.7);
fill.position.set(-5, 4, -4);
viewScene.add(fill);

const world = buildWorld();

// ---------------------------------------------------------------- cameras

const CENTER = new THREE.Vector3(0, 0.9, 0);
const QUAD_VIEWS = [
  // FRONT (model faces +Z), LEFT profile (face right), RIGHT, BACK
  { pos: [0, 0.9, 6], look: [0, 0.9, 0] },
  { pos: [-6, 0.9, 0], look: [0, 0.9, 0] },
  { pos: [6, 0.9, 0], look: [0, 0.9, 0] },
  { pos: [0, 0.9, -6], look: [0, 0.9, 0] },
];
const quadCams = QUAD_VIEWS.map(({ pos, look }) => {
  const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 30);
  cam.position.set(...pos);
  cam.lookAt(...look);
  return cam;
});

const turnCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 40);
const worldCam = new THREE.PerspectiveCamera(55, 1, 0.1, 90);

// -------------------------------------------------------------- resizing

let lowW = 640;
let lowH = 360;

function resize() {
  const w = window.innerWidth;
  const h = window.innerHeight;
  renderer.setSize(w, h, false);
  canvas.style.width = `${w}px`;
  canvas.style.height = `${h}px`;

  // low-res target: ~1/2.5 of the display, multiple of 4 for quad panels
  lowW = Math.min(768, Math.max(320, Math.round(w / 2.5)));
  lowW -= lowW % 4;
  lowH = Math.max(180, Math.round((lowW * h) / w));
  post.setSize(lowW, lowH);

  // quad cameras: fit height ~2.6 m, width follows the panel aspect
  // (never narrower than the arm span, even on portrait windows)
  const panelW = lowW / 4;
  let halfH = 1.3;
  let halfW = halfH * (panelW / lowH);
  if (halfW < 0.58) {
    halfW = 0.58;
    halfH = halfW * (lowH / panelW);
  }
  for (const cam of quadCams) {
    cam.left = -halfW;
    cam.right = halfW;
    cam.top = halfH;
    cam.bottom = -halfH;
    cam.updateProjectionMatrix();
  }

  // turntable ortho: fit the character
  let tHalfH = 1.25;
  let tHalfW = tHalfH * (w / h);
  if (tHalfW < 0.65) {
    tHalfW = 0.65;
    tHalfH = tHalfW * (h / w);
  }
  turnCam.left = -tHalfW;
  turnCam.right = tHalfW;
  turnCam.top = tHalfH;
  turnCam.bottom = -tHalfH;
  turnCam.updateProjectionMatrix();

  worldCam.aspect = w / h;
  worldCam.updateProjectionMatrix();
}
window.addEventListener('resize', resize);

// ------------------------------------------------------------ drag orbit

canvas.addEventListener('pointerdown', (e) => {
  state.dragging = true;
  state.lastX = e.clientX;
  canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener('pointermove', (e) => {
  if (!state.dragging) return;
  const dx = e.clientX - state.lastX;
  state.lastX = e.clientX;
  if (state.mode === 'turn') state.turnAngle -= dx * 0.008;
  if (state.mode === 'world') state.worldAngle -= dx * 0.008;
});
canvas.addEventListener('pointerup', () => { state.dragging = false; });

// ------------------------------------------------------------------- UI

const $ = (id) => document.getElementById(id);
const btns = {
  quad: $('btn-quad'), turn: $('btn-turn'), world: $('btn-world'),
  idle: $('btn-idle'), walk: $('btn-walk'),
  bones: $('btn-bones'), wire: $('btn-wire'),
};

function setActive(el, on) { el.classList.toggle('active', on); }

function setMode(mode) {
  state.mode = mode;
  setActive(btns.quad, mode === 'quad');
  setActive(btns.turn, mode === 'turn');
  setActive(btns.world, mode === 'world');
  panelLabels.classList.toggle('hidden', mode !== 'quad');
  viewTitle.textContent =
    mode === 'quad' ? 'VIEW: 4-WAY' : mode === 'turn' ? 'VIEW: 360' : 'VIEW: WORLD';
  // move the character between scenes
  btns.idle.disabled = mode === 'world';   // walking the path = always Walk
  if (character) {
    if (mode === 'world') {
      character.root.removeFromParent();
      world.scene.add(character.root);
      if (state.anim !== 'Walk') state.animBeforeWorld = state.anim;
      setAnim('Walk', true);
    } else {
      character.root.removeFromParent();
      viewScene.add(character.root);
      character.root.position.set(0, 0, 0);
      character.root.rotation.set(0, 0, 0);
      setAnim(state.animBeforeWorld || 'Idle', true);
    }
  }
  document.getElementById('grid-bg').style.opacity = mode === 'world' ? '0' : '1';
}

function setAnim(name, force = false) {
  if (!force && state.anim === name) return;
  state.anim = name;
  setActive(btns.idle, name === 'Idle');
  setActive(btns.walk, name === 'Walk');
  character?.play(name);
}

btns.quad.addEventListener('click', () => setMode('quad'));
btns.turn.addEventListener('click', () => setMode('turn'));
btns.world.addEventListener('click', () => setMode('world'));
btns.idle.addEventListener('click', () => setAnim('Idle'));
btns.walk.addEventListener('click', () => setAnim('Walk'));
btns.bones.addEventListener('click', () => {
  state.bones = !state.bones;
  setActive(btns.bones, state.bones);
  if (character) character.bonesGroup.visible = state.bones;
});
btns.wire.addEventListener('click', () => {
  state.wire = !state.wire;
  setActive(btns.wire, state.wire);
  character?.setWireframe(state.wire);
});

// ------------------------------------------------------------- rendering

let character = null;
const clock = new THREE.Clock();
let fpsSmooth = 60;
let frames = 0;
let fpsTimer = 0;

function renderQuad(rt) {
  const panelW = Math.floor(rt.width / 4);
  // Write the rects onto the render target itself: the shadow pass rebinds
  // the target mid-render, and setRenderTarget() re-applies rt.viewport /
  // rt.scissor / rt.scissorTest — renderer.setViewport would get overwritten.
  rt.scissorTest = true;
  for (let i = 0; i < 4; i++) {
    rt.viewport.set(i * panelW, 0, panelW, rt.height);
    rt.scissor.set(i * panelW, 0, panelW, rt.height);
    renderer.render(viewScene, quadCams[i]);
  }
  rt.scissorTest = false;
  rt.viewport.set(0, 0, rt.width, rt.height);
  rt.scissor.set(0, 0, rt.width, rt.height);
}

function renderTurn() {
  renderer.setViewport(0, 0, lowW, lowH);
  renderer.render(viewScene, turnCam);
}

function renderWorld() {
  renderer.setViewport(0, 0, lowW, lowH);
  renderer.render(world.scene, worldCam);
}

const params = new URLSearchParams(location.search);

// ------------------------------------------------------- talking-head shot
const TALK_POS = new THREE.Vector3(1.55, 0, -1.15); // warm pedestal rim light
const talkHead = new THREE.Vector3();

function enterTalk() {
  document.querySelectorAll('.hud, #controls')
    .forEach((el) => el.classList.add('hidden'));
  state.bones = false;
  setMode('world');          // move into the ruins (locks Walk)
  setAnim('Talk');           // then override with the talk clip
  character.setOverlay(false);
  worldCam.fov = 36;         // tighter lens for portrait compression
  worldCam.updateProjectionMatrix();
  state.talk = true;
}

function updateTalkShot(t) {
  const root = character.root;
  root.position.copy(TALK_POS);
  // slow interview drift around the head
  const az = 0.55 + Math.sin(t * 0.22) * 0.10;
  const dist = 1.18 + Math.sin(t * 0.17) * 0.03;
  const h = 1.60 + Math.sin(t * 0.31) * 0.015;
  talkHead.set(TALK_POS.x, 1.575, TALK_POS.z);
  const cx = talkHead.x + Math.sin(az) * dist;
  const cz = talkHead.z + Math.cos(az) * dist;
  worldCam.position.set(cx, h, cz);
  worldCam.lookAt(talkHead.x, talkHead.y - 0.05, talkHead.z);
  // character faces the lens, glancing slightly off-camera
  root.lookAt(cx, TALK_POS.y, cz);
  root.rotateY(-0.16);
}

function frame() {
  const dt = Math.min(clock.getDelta(), 0.1);
  const t = clock.elapsedTime;

  // fps
  frames++;
  fpsTimer += dt;
  if (fpsTimer >= 0.5) {
    fpsSmooth = frames / fpsTimer;
    frames = 0;
    fpsTimer = 0;
    statsEl.textContent = `${Math.round(fpsSmooth)} FPS\n${lowW}x${lowH} PS2`;
    statsEl.style.whiteSpace = 'pre';
  }

  character?.mixer.update(dt);
  character?.updateOverlay();

  if (state.mode === 'world') {
    if (state.talk) {
      world.update(dt, t, null);      // glow pulse only — no path walking
      updateTalkShot(t);
    } else {
      world.update(dt, t, character?.root);
      if (!state.dragging) state.worldAngle += dt * 0.06;
      const a = state.worldAngle;
      worldCam.position.set(
        Math.sin(a) * 13, 4.6, Math.cos(a) * 13,
      );
      worldCam.lookAt(0, 1.1, 0);
    }
    post.renderLow(renderWorld);
  } else if (state.mode === 'turn') {
    if (!state.dragging) state.turnAngle += dt * 0.45;
    const a = state.turnAngle;
    turnCam.position.set(Math.sin(a) * 6, 0.9, Math.cos(a) * 6);
    turnCam.lookAt(CENTER);
    post.renderLow(renderTurn);
  } else {
    post.renderLow(renderQuad);
  }

  // debug: ?raw=1 bypasses the post pipeline, ?only=N renders one panel
  if (params.has('raw') || params.has('only')) {
    renderer.setRenderTarget(null);
    renderer.setScissorTest(false);
    const w = window.innerWidth;
    const h = window.innerHeight;
    if (params.has('only')) {
      const i = Math.min(3, Math.max(0, +params.get('only')));
      const panelW = Math.floor(w / 4);
      renderer.setViewport(i * panelW, 0, panelW, h);
      renderer.render(viewScene, quadCams[i]);
    } else {
      renderer.setViewport(0, 0, w, h);
      renderer.render(viewScene, quadCams[0]);
    }
  }
}

// ------------------------------------------------------------------ boot

async function boot() {
  resize();
  try {
    character = await loadCharacter(characterUrl, (p) => {
      loadBar.style.width = `${Math.round(p * 100)}%`;
    });
  } catch (err) {
    loadingEl.innerHTML = `<span>FAILED TO LOAD GLB</span><span style="font-size:10px">${err.message}</span>`;
    console.error(err);
    return;
  }
  viewScene.add(character.root);
  character.bonesGroup.visible = state.bones;
  character.play('Idle');

  statsLeft.textContent =
    `TRIS ${character.triCount}  BONES ${character.deformCount}`;
  statsRight.textContent = 'GLB // SKINNED';

  if (params.has('talk')) enterTalk();

  loadingEl.classList.add('hidden');
  renderer.setAnimationLoop(frame);
}

boot();

// debug handle (used by automated smoke tests)
window.__ps2 = {
  get info() {
    return {
      mode: state.mode,
      low: [lowW, lowH],
      cam: quadCams.map((c) => ({
        pos: c.position.toArray().map((v) => +v.toFixed(2)),
        l: +c.left.toFixed(3), r: +c.right.toFixed(3),
        t: +c.top.toFixed(3), b: +c.bottom.toFixed(3),
      })),
      rootPos: character?.root.getWorldPosition(new THREE.Vector3())
        .toArray().map((v) => +v.toFixed(3)) ?? null,
      rootScale: character?.root.scale.toArray() ?? null,
      inView: character?.root.parent === viewScene,
      actions: character ? Object.keys(character.actions) : [],
      drawingBuffer: renderer.getDrawingBufferSize(new THREE.Vector2()).toArray(),
    };
  },
  animInfo() {
    if (!character) return null;
    const names = [];
    let shin = null;
    let hips = null;
    character.root.traverse((o) => {
      if (names.length < 60) names.push(o.name);
      if (o.name.startsWith('shin')) shin = shin || o;
      if (o.name === 'hips') hips = o;
    });
    return {
      mixerTime: +character.mixer.time.toFixed(3),
      action: state.anim,
      actionTime: +((character.actions[state.anim]?.time) ?? -1).toFixed(3),
      shinName: shin?.name ?? null,
      shinEuler: shin ? [shin.rotation.x, shin.rotation.y, shin.rotation.z]
        .map((v) => +v.toFixed(3)) : null,
      hipsEuler: hips ? [hips.rotation.x, hips.rotation.y, hips.rotation.z]
        .map((v) => +v.toFixed(3)) : null,
      names,
    };
  },
  // sample one row of the low-res RT: returns [xStart, xEnd] runs with alpha>0
  readRow(y) {
    const rt = post.rt;
    const px = new Uint8Array(rt.width * 4);
    renderer.readRenderTargetPixels(rt, 0, y, rt.width, 1, px);
    const runs = [];
    let start = -1;
    for (let x = 0; x < rt.width; x++) {
      const a = px[x * 4 + 3];
      if (a > 10 && start < 0) start = x;
      if ((a <= 10 || x === rt.width - 1) && start >= 0) {
        runs.push([start, a <= 10 ? x : x + 1]);
        start = -1;
      }
    }
    return { w: rt.width, h: rt.height, runs };
  },
};
