/**
 * Character loading: GLB + AnimationMixer + Blender-style rig overlay
 * (yellow-green bone lines, yellow control rings, blue IK poles).
 */
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const COL_DEFORM = new THREE.Color(0xd8e04a);
const COL_CTRL = new THREE.Color(0xf5d800);
const COL_IK = new THREE.Color(0x4a90e2);
const COL_JOINT = new THREE.Color(0xfafade);

const RING_SEGMENTS = 28;

function circleGeometry(radius) {
  const pts = [];
  for (let i = 0; i < RING_SEGMENTS; i++) {
    const a = (i / RING_SEGMENTS) * Math.PI * 2;
    // circle in the XZ plane => horizontal ring once oriented
    pts.push(new THREE.Vector3(Math.cos(a) * radius, 0, Math.sin(a) * radius));
  }
  const geo = new THREE.BufferGeometry().setFromPoints(pts);
  return geo;
}

function diamondGeometry(rx, rz) {
  const pts = [
    new THREE.Vector3(0, 0, rz),
    new THREE.Vector3(rx, 0, 0),
    new THREE.Vector3(0, 0, -rz),
    new THREE.Vector3(-rx, 0, 0),
  ];
  return new THREE.BufferGeometry().setFromPoints(pts);
}

function fixTextureFilters(root) {
  root.traverse((o) => {
    if (!o.isMesh) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of mats) {
      if (!m) continue;
      m.roughness = Math.min(1, Math.max(0.85, m.roughness ?? 1));
      if (m.metalness !== undefined) m.metalness = 0;
      const texs = [
        m.map, m.normalMap, m.emissiveMap, m.metalnessMap, m.roughnessMap,
      ].filter(Boolean);
      for (const t of texs) {
        t.magFilter = THREE.NearestFilter;
        t.minFilter = THREE.NearestMipmapLinearFilter;
        t.anisotropy = 1;
        t.generateMipmaps = true;
      }
    }
  });
}

export async function loadCharacter(url, onProgress) {
  const loader = new GLTFLoader();
  const gltf = await loader.loadAsync(url, (e) => {
    if (onProgress && e.total) onProgress(e.loaded / e.total);
  });

  const root = gltf.scene;
  root.name = 'Character';
  // resolve world matrices now — widget orientation reads them at build time
  root.updateMatrixWorld(true);
  root.traverse((o) => {
    if (o.isMesh) {
      o.castShadow = true;
      o.receiveShadow = true;
    }
  });
  fixTextureFilters(root);

  // animation clips
  const mixer = new THREE.AnimationMixer(root);
  const actions = {};
  let triCount = 0;
  for (const clip of gltf.animations) {
    actions[clip.name] = mixer.clipAction(clip);
  }
  root.traverse((o) => {
    if (o.isMesh && o.geometry) {
      const idx = o.geometry.index;
      triCount += idx ? idx.count / 3 : o.geometry.attributes.position.count / 3;
    }
  });

  // ---------------------------------------------------------- rig overlay
  const bonesGroup = new THREE.Group();
  bonesGroup.name = 'RigOverlay';
  bonesGroup.visible = false;
  root.add(bonesGroup);

  const boneList = [];
  let boneCount = 0;
  let deformCount = 0;
  root.traverse((o) => {
    if (o.isBone) {
      boneList.push(o);
      boneCount++;
      if (!/^(IK_|Pole_|CTRL_)/.test(o.name)) deformCount++;
    }
  });

  // line segments: parent -> bone, colored by bone type
  const segs = [];
  const colors = [];
  const tmpA = new THREE.Vector3();
  const tmpB = new THREE.Vector3();
  const colorFor = (name) =>
    name.startsWith('Pole_') || name.startsWith('IK_')
      ? COL_IK
      : name.startsWith('CTRL_')
        ? COL_CTRL
        : COL_DEFORM;
  for (const b of boneList) {
    if (!b.parent || !b.parent.isBone) continue;
    segs.push(0, 0, 0, 0, 0, 0); // placeholder, updated per frame
    const c = colorFor(b.name);
    colors.push(c.r, c.g, c.b, c.r, c.g, c.b);
  }
  const lineGeo = new THREE.BufferGeometry();
  lineGeo.setAttribute(
    'position',
    new THREE.Float32BufferAttribute(new Float32Array(segs.length), 3),
  );
  lineGeo.setAttribute(
    'color',
    new THREE.Float32BufferAttribute(new Float32Array(colors), 3),
  );
  const lineMat = new THREE.LineBasicMaterial({
    vertexColors: true,
    depthTest: false,
    transparent: true,
  });
  const boneLines = new THREE.LineSegments(lineGeo, lineMat);
  boneLines.frustumCulled = false;
  bonesGroup.add(boneLines);

  // joint dots
  const jointGeo = new THREE.BufferGeometry();
  jointGeo.setAttribute(
    'position',
    new THREE.Float32BufferAttribute(new Float32Array(boneList.length * 3), 3),
  );
  const jointMat = new THREE.PointsMaterial({
    color: COL_JOINT,
    size: 5,
    sizeAttenuation: false,
    depthTest: false,
    transparent: true,
  });
  const joints = new THREE.Points(jointGeo, jointMat);
  joints.frustumCulled = false;
  bonesGroup.add(joints);

  // control widgets (rings / diamond), horizontal, parented to their bones
  const widgetMat = new THREE.LineBasicMaterial({
    color: COL_CTRL,
    depthTest: false,
    transparent: true,
  });
  const widgets = [];
  // GLTFLoader sanitizes node names (PropertyBinding.sanitizeNodeName strips
  // dots: "IK_foot.L" -> "IK_footL"), so match with dots removed on both sides
  const findBone = (frag) => {
    const key = frag.replace(/[.\s]/g, '');
    return boneList.find((b) => b.name.replace(/[.\s]/g, '') === key);
  };
  const attach = (bone, geo) => {
    if (!bone) return;
    // orient so the ring lies in the world XZ plane at rest
    const q = new THREE.Quaternion();
    bone.getWorldQuaternion(q);
    const ring = new THREE.LineLoop(geo, widgetMat);
    ring.quaternion.copy(q.invert());
    ring.frustumCulled = false;
    bone.add(ring);
    widgets.push(ring);
  };
  attach(findBone('CTRL_waist'), circleGeometry(0.2));
  attach(findBone('IK_foot.L'), circleGeometry(0.12));
  attach(findBone('IK_foot.R'), circleGeometry(0.12));
  attach(findBone('CTRL_hand.L'), circleGeometry(0.085));
  attach(findBone('CTRL_hand.R'), circleGeometry(0.085));
  attach(findBone('CTRL_root'), diamondGeometry(0.34, 0.26));

  // per-frame overlay refresh
  const posAttr = lineGeo.attributes.position;
  const jointAttr = jointGeo.attributes.position;
  function updateOverlay() {
    if (!bonesGroup.visible) return;
    let i = 0;
    let j = 0;
    for (const b of boneList) {
      b.getWorldPosition(tmpB);
      jointAttr.setXYZ(j++, tmpB.x, tmpB.y, tmpB.z);
      if (b.parent && b.parent.isBone) {
        b.parent.getWorldPosition(tmpA);
        posAttr.setXYZ(i, tmpA.x, tmpA.y, tmpA.z);
        posAttr.setXYZ(i + 1, tmpB.x, tmpB.y, tmpB.z);
        i += 2;
      }
    }
    posAttr.needsUpdate = true;
    jointAttr.needsUpdate = true;
  }

  return {
    root,
    mixer,
    actions,
    updateOverlay,
    setOverlay(on) {
      bonesGroup.visible = on;
      for (const w of widgets) w.visible = on;
    },
    triCount: Math.round(triCount),
    boneCount,
    deformCount,
    bonesGroup,
    play(name) {
      const next = actions[name];
      if (!next) return;
      for (const [n, a] of Object.entries(actions)) {
        if (n === name) {
          a.reset().fadeIn(0.25).play();
        } else if (a.isRunning()) {
          a.fadeOut(0.25);
        }
      }
    },
    setWireframe(on) {
      root.traverse((o) => {
        if (!o.isMesh) return;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of mats) m.wireframe = on;
      });
    },
    dispose() {
      mixer.stopAllAction();
      root.traverse((o) => {
        if (o.isMesh) {
          o.geometry?.dispose();
          const mats = Array.isArray(o.material) ? o.material : [o.material];
          for (const m of mats) {
            m.map?.dispose();
            m.dispose();
          }
        }
      });
      lineGeo.dispose();
      lineMat.dispose();
      jointGeo.dispose();
      jointMat.dispose();
      widgetMat.dispose();
    },
  };
}
