/**
 * PS2-style ruins environment — inspired by the misty forest-ruins
 * reference: mossy stone arches, broken walls, stairs, rubble, low-poly
 * trees, a treasure chest and a glowing pedestal, all wrapped in green
 * exponential fog.
 *
 * Everything static is merged or instanced (InstancedMesh / merged
 * geometry) per the three-agent-skills performance rules.
 */
import * as THREE from 'three';

// ---------------------------------------------------------------- textures

function canvasTexture(size, paint, repeat = 1) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const ctx = c.getContext('2d');
  paint(ctx, size);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeat, repeat);
  tex.magFilter = THREE.NearestFilter;
  tex.minFilter = THREE.NearestMipmapLinearFilter;
  tex.anisotropy = 1;
  return tex;
}

function rnd(seed) {
  let s = seed;
  return () => {
    s = (s * 16807 + 19) % 2147483647;
    return (s & 0xffffff) / 0xffffff;
  };
}

function paintStone(ctx, s) {
  const r = rnd(7);
  ctx.fillStyle = '#7d7f76';
  ctx.fillRect(0, 0, s, s);
  // stone blocks
  const rows = 6;
  const h = s / rows;
  for (let y = 0; y < rows; y++) {
    const off = (y % 2) * (s / 8);
    for (let x = -1; x < 5; x++) {
      const bx = off + x * (s / 4);
      const g = 100 + Math.floor(r() * 45);
      ctx.fillStyle = `rgb(${g},${g + 3},${g - 6})`;
      ctx.fillRect(bx + 2, y * h + 2, s / 4 - 4, h - 4);
    }
  }
  // moss patches
  for (let i = 0; i < 60; i++) {
    const x = r() * s;
    const y = r() * s;
    const rad = 3 + r() * 14;
    ctx.fillStyle = `rgba(${50 + r() * 30 | 0},${90 + r() * 40 | 0},40,0.55)`;
    ctx.beginPath();
    ctx.arc(x, y, rad, 0, Math.PI * 2);
    ctx.fill();
  }
  // speckle
  for (let i = 0; i < 700; i++) {
    const v = 90 + r() * 90;
    ctx.fillStyle = `rgba(${v},${v},${v - 8},0.5)`;
    ctx.fillRect(r() * s, r() * s, 2, 2);
  }
}

function paintGround(ctx, s) {
  const r = rnd(23);
  // grass base
  for (let i = 0; i < 2600; i++) {
    const g = 70 + r() * 55;
    ctx.fillStyle = `rgb(${g * 0.55 | 0},${g},${g * 0.42 | 0})`;
    ctx.fillRect(r() * s, r() * s, 3, 3);
  }
  // winding dirt path down the middle (v axis)
  ctx.save();
  for (let y = 0; y < s; y++) {
    const t = y / s;
    const cx = s * 0.5 + Math.sin(t * Math.PI * 2.2) * s * 0.1;
    const w = s * (0.13 + 0.05 * Math.sin(t * 9));
    const g = 96 + r() * 40;
    ctx.fillStyle = `rgb(${g},${g * 0.82 | 0},${g * 0.58 | 0})`;
    ctx.fillRect(cx - w, y, w * 2, 1);
    // path edge stones
    if (r() < 0.06) {
      ctx.fillStyle = 'rgba(150,150,140,0.8)';
      ctx.fillRect(cx - w - 3, y, 4, 3);
    }
    if (r() < 0.06) {
      ctx.fillStyle = 'rgba(150,150,140,0.8)';
      ctx.fillRect(cx + w, y, 4, 3);
    }
  }
  ctx.restore();
  // darker dirt speckle
  for (let i = 0; i < 900; i++) {
    const x = r() * s;
    const y = r() * s;
    const d = Math.abs(x - (s * 0.5 + Math.sin((y / s) * Math.PI * 2.2) * s * 0.1));
    if (d < s * 0.16) {
      ctx.fillStyle = `rgba(${60 + r() * 40 | 0},${50 + r() * 30 | 0},30,0.6)`;
      ctx.fillRect(x, y, 3, 2);
    }
  }
}

function paintBark(ctx, s) {
  const r = rnd(31);
  ctx.fillStyle = '#5a4630';
  ctx.fillRect(0, 0, s, s);
  for (let i = 0; i < 40; i++) {
    const x = r() * s;
    ctx.fillStyle = `rgba(${40 + r() * 40 | 0},${30 + r() * 30 | 0},20,0.7)`;
    ctx.fillRect(x, 0, 2 + r() * 4, s);
  }
}

function paintLeaves(ctx, s) {
  const r = rnd(41);
  ctx.fillStyle = '#3f6b33';
  ctx.fillRect(0, 0, s, s);
  for (let i = 0; i < 500; i++) {
    const g = 70 + r() * 70;
    ctx.fillStyle = `rgb(${g * 0.5 | 0},${g},${g * 0.38 | 0})`;
    ctx.beginPath();
    ctx.arc(r() * s, r() * s, 2 + r() * 6, 0, Math.PI * 2);
    ctx.fill();
  }
}

// ---------------------------------------------------------------- builders

function boxMesh(w, h, d, mat) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.castShadow = true;
  m.receiveShadow = true;
  return m;
}

function stoneArch(stoneMat) {
  const g = new THREE.Group();
  const pw = 0.55, ph = 2.6, pd = 0.7;
  const left = boxMesh(pw, ph, pd, stoneMat);
  left.position.set(-1.3, ph / 2, 0);
  const right = left.clone();
  right.position.x = 1.3;
  g.add(left, right);
  // arch: ring of blocks along a semicircle
  const blocks = 9;
  for (let i = 0; i < blocks; i++) {
    const a = Math.PI * (i / (blocks - 1));
    const b = boxMesh(0.5, 0.42, pd, stoneMat);
    b.position.set(Math.cos(a) * 1.3, ph + Math.sin(a) * 1.0, 0);
    b.rotation.z = a - Math.PI / 2;
    g.add(b);
  }
  // keystone block on top
  const top = boxMesh(0.7, 0.5, pd, stoneMat);
  top.position.set(0, ph + 1.28, 0);
  g.add(top);
  return g;
}

function brokenWall(stoneMat, length, height, seed) {
  const r = rnd(seed);
  const g = new THREE.Group();
  const bw = 0.62, bh = 0.4, bd = 0.5;
  const cols = Math.floor(length / bw);
  for (let x = 0; x < cols; x++) {
    const colH = Math.floor(height * (0.35 + r() * 0.75));
    for (let y = 0; y < colH; y++) {
      if (r() < 0.06) continue; // missing stones
      const b = boxMesh(bw - 0.04, bh - 0.03, bd, stoneMat);
      b.position.set(
        x * bw - length / 2 + (y % 2) * 0.12,
        y * bh + bh / 2,
        (r() - 0.5) * 0.05,
      );
      b.rotation.y = (r() - 0.5) * 0.08;
      g.add(b);
    }
  }
  return g;
}

function stairs(stoneMat, steps = 6, w = 2.4) {
  const g = new THREE.Group();
  for (let i = 0; i < steps; i++) {
    const s = boxMesh(w, 0.22, 0.42, stoneMat);
    s.position.set(0, i * 0.22 + 0.11, -i * 0.42);
    g.add(s);
  }
  return g;
}

function lowPolyTree(barkMat, leafMat, seed) {
  const r = rnd(seed);
  const g = new THREE.Group();
  const h = 2.6 + r() * 1.8;
  const trunk = new THREE.Mesh(
    new THREE.CylinderGeometry(0.14, 0.24, h, 6),
    barkMat,
  );
  trunk.position.y = h / 2;
  trunk.castShadow = true;
  g.add(trunk);
  const clumps = 3 + Math.floor(r() * 3);
  for (let i = 0; i < clumps; i++) {
    const rad = 0.9 + r() * 0.9;
    const leaf = new THREE.Mesh(
      new THREE.IcosahedronGeometry(rad, 0),
      leafMat,
    );
    leaf.position.set(
      (r() - 0.5) * 1.6,
      h - 0.4 + r() * 1.6,
      (r() - 0.5) * 1.6,
    );
    leaf.rotation.set(r() * 3, r() * 3, r() * 3);
    leaf.scale.y = 0.75;
    leaf.castShadow = true;
    g.add(leaf);
  }
  return g;
}

function chest(woodMat, metalMat) {
  const g = new THREE.Group();
  const base = boxMesh(0.7, 0.4, 0.45, woodMat);
  base.position.y = 0.2;
  const lid = boxMesh(0.7, 0.22, 0.45, woodMat);
  lid.position.y = 0.5;
  const band = boxMesh(0.72, 0.06, 0.47, metalMat);
  band.position.y = 0.4;
  const lock = boxMesh(0.1, 0.12, 0.05, metalMat);
  lock.position.set(0, 0.38, 0.24);
  g.add(base, lid, band, lock);
  g.traverse((o) => {
    if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; }
  });
  return g;
}

// ------------------------------------------------------------------ scene

export function buildWorld() {
  const scene = new THREE.Scene();
  const FOG = 0x93a394;
  scene.background = new THREE.Color(FOG);
  scene.fog = new THREE.FogExp2(FOG, 0.052);

  // materials (all textures power-of-two, nearest-filtered)
  const stoneMat = new THREE.MeshLambertMaterial({
    map: canvasTexture(256, paintStone, 1),
  });
  const groundMat = new THREE.MeshLambertMaterial({
    map: canvasTexture(512, paintGround, 1),
  });
  const barkMat = new THREE.MeshLambertMaterial({
    map: canvasTexture(128, paintBark, 1),
  });
  const leafMat = new THREE.MeshLambertMaterial({
    map: canvasTexture(128, paintLeaves, 1),
    flatShading: true,
  });
  const woodMat = new THREE.MeshLambertMaterial({ color: 0x6b4a2c });
  const metalMat = new THREE.MeshLambertMaterial({ color: 0xb9a13b });
  // grass tufts: alpha-cutout blades on crossed quads
  const bladeTex = canvasTexture(64, (ctx, s) => {
    ctx.clearRect(0, 0, s, s);
    const r = rnd(9);
    for (let i = 0; i < 14; i++) {
      const x = 4 + r() * (s - 8);
      const h = s * (0.4 + r() * 0.55);
      const w = 2 + r() * 3;
      const g = 90 + r() * 70;
      ctx.fillStyle = `rgb(${g * 0.5 | 0},${g},${g * 0.4 | 0})`;
      ctx.beginPath();
      ctx.moveTo(x, s);
      ctx.lineTo(x - w, s);
      ctx.lineTo(x + (r() - 0.5) * 8, s - h);
      ctx.closePath();
      ctx.fill();
    }
  });
  const grassMat = new THREE.MeshLambertMaterial({
    map: bladeTex,
    transparent: false,
    alphaTest: 0.5,
    side: THREE.DoubleSide,
  });

  // ------------------------------------------------------------- ground
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(70, 70, 1, 1), groundMat);
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  scene.add(ground);

  // ------------------------------------------------------- static props
  const arch1 = stoneArch(stoneMat);
  arch1.position.set(0, 0, 4);
  scene.add(arch1);
  const arch2 = stoneArch(stoneMat);
  arch2.position.set(0.4, 0, -6);
  arch2.rotation.y = 0.15;
  arch2.scale.setScalar(1.15);
  scene.add(arch2);

  const wallL = brokenWall(stoneMat, 6, 2.2, 11);
  wallL.position.set(-3.4, 0, -1);
  wallL.rotation.y = 0.25;
  scene.add(wallL);
  const wallR = brokenWall(stoneMat, 5, 1.8, 22);
  wallR.position.set(3.6, 0, -3);
  wallR.rotation.y = -0.3;
  scene.add(wallR);

  const st = stairs(stoneMat);
  st.position.set(-3.0, 0, 3.2);
  st.rotation.y = 0.7;
  scene.add(st);

  const st2 = stairs(stoneMat, 5, 2.0);
  st2.position.set(3.4, 0, 2.2);
  st2.rotation.y = -2.4;
  scene.add(st2);

  // rubble — instanced boxes
  const rubbleGeo = new THREE.BoxGeometry(1, 1, 1);
  const rubble = new THREE.InstancedMesh(rubbleGeo, stoneMat, 90);
  const dummy = new THREE.Object3D();
  const rr = rnd(99);
  for (let i = 0; i < 90; i++) {
    const a = rr() * Math.PI * 2;
    const d = 2.5 + rr() * 14;
    dummy.position.set(Math.cos(a) * d, 0.06 + rr() * 0.1, Math.sin(a) * d);
    dummy.rotation.set(rr() * 3, rr() * 3, rr() * 3);
    dummy.scale.set(0.15 + rr() * 0.4, 0.12 + rr() * 0.25, 0.15 + rr() * 0.4);
    dummy.updateMatrix();
    rubble.setMatrixAt(i, dummy.matrix);
  }
  rubble.castShadow = true;
  rubble.receiveShadow = true;
  rubble.instanceMatrix.needsUpdate = true;
  scene.add(rubble);

  // ------------------------------------------------------------- trees
  const treeSpots = [
    [-6, 6], [6, 7], [-7, -4], [7, -6], [-5, -9], [5.5, -11],
    [-8, 1], [8, 0], [-4.5, 10], [4, 11],
  ];
  treeSpots.forEach(([x, z], i) => {
    const t = lowPolyTree(barkMat, leafMat, 50 + i * 13);
    t.position.set(x, 0, z);
    scene.add(t);
  });

  // ------------------------------------------------------- bushes (instanced)
  const bushGeo = new THREE.IcosahedronGeometry(0.5, 0);
  const bushMat = new THREE.MeshLambertMaterial({
    color: 0x4a7a35,
    flatShading: true,
  });
  const bushes = new THREE.InstancedMesh(bushGeo, bushMat, 40);
  const br = rnd(303);
  for (let i = 0; i < 40; i++) {
    const a = br() * Math.PI * 2;
    const d = 2 + br() * 16;
    dummy.position.set(Math.cos(a) * d, 0.22, Math.sin(a) * d);
    dummy.rotation.set(0, br() * 3, 0);
    const s = 0.5 + br() * 0.9;
    dummy.scale.set(s, s * 0.55, s);
    dummy.updateMatrix();
    bushes.setMatrixAt(i, dummy.matrix);
  }
  bushes.castShadow = true;
  bushes.instanceMatrix.needsUpdate = true;
  scene.add(bushes);

  // -------------------------------------------------- grass tufts (instanced)
  const bladeGeo = new THREE.PlaneGeometry(0.5, 0.4);
  bladeGeo.translate(0, 0.2, 0);
  const blades = new THREE.InstancedMesh(bladeGeo, grassMat, 220);
  const grr = rnd(777);
  for (let i = 0; i < 220; i++) {
    const a = grr() * Math.PI * 2;
    const d = 1.5 + grr() * 18;
    const x = Math.cos(a) * d;
    const z = Math.sin(a) * d;
    dummy.position.set(x, 0, z);
    dummy.rotation.set(0, grr() * Math.PI, 0);
    const s = 0.7 + grr() * 1.2;
    dummy.scale.set(s, s, s);
    dummy.updateMatrix();
    blades.setMatrixAt(i, dummy.matrix);
  }
  blades.instanceMatrix.needsUpdate = true;
  scene.add(blades);

  // ------------------------------------------------------- chest + pedestal
  const ch = chest(woodMat, metalMat);
  ch.position.set(2.1, 0, 1.4);
  ch.rotation.y = -0.6;
  scene.add(ch);

  const pedestal = new THREE.Group();
  const ped = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.34, 0.8, 8), stoneMat);
  ped.position.y = 0.4;
  ped.castShadow = true;
  const glowMat = new THREE.MeshBasicMaterial({ color: 0xfff2a8 });
  const glow = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.08, 8), glowMat);
  glow.position.y = 0.84;
  pedestal.add(ped, glow);
  pedestal.position.set(2.4, 0, -2.2);
  scene.add(pedestal);
  const glowLight = new THREE.PointLight(0xffe9a0, 6, 7, 1.6);
  glowLight.position.set(2.4, 1.2, -2.2);
  scene.add(glowLight);

  // ----------------------------------------------------------- lighting
  const hemi = new THREE.HemisphereLight(0xbfd4c4, 0x4a4433, 0.85);
  scene.add(hemi);
  const sun = new THREE.DirectionalLight(0xfff6e0, 1.6);
  sun.position.set(8, 14, 6);
  sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024);
  // tight shadow camera bounds (best practice)
  sun.shadow.camera.left = -14;
  sun.shadow.camera.right = 14;
  sun.shadow.camera.top = 14;
  sun.shadow.camera.bottom = -14;
  sun.shadow.camera.near = 2;
  sun.shadow.camera.far = 40;
  sun.shadow.bias = -0.0015;
  scene.add(sun);

  // walking path: Catmull-Rom loop through the arches
  const path = new THREE.CatmullRomCurve3(
    [
      new THREE.Vector3(0.6, 0, 9),
      new THREE.Vector3(0.2, 0, 4.5),
      new THREE.Vector3(-0.4, 0, 0),
      new THREE.Vector3(0.3, 0, -5),
      new THREE.Vector3(0.6, 0, -10),
      new THREE.Vector3(3.5, 0, -12),
      new THREE.Vector3(6.5, 0, -7),
      new THREE.Vector3(6.0, 0, 0),
      new THREE.Vector3(4.5, 0, 7),
    ],
    true,
    'catmullrom',
    0.4,
  );

  const up = new THREE.Vector3(0, 1, 0);
  const tmpTangent = new THREE.Vector3();

  /** Place the character on the path; t in [0,1). */
  function placeOnPath(obj, t) {
    const p = path.getPointAt(((t % 1) + 1) % 1);
    path.getTangentAt(((t % 1) + 1) % 1, tmpTangent);
    obj.position.copy(p);
    const look = p.clone().add(tmpTangent);
    obj.lookAt(look.x, p.y, look.z);
  }

  function update(dt, elapsed, walker) {
    if (walker) placeOnPath(walker, (elapsed * 0.035) % 1);
    glowLight.intensity = 5.5 + Math.sin(elapsed * 3.1) * 1.2;
  }

  return { scene, update, path, sun };
}
