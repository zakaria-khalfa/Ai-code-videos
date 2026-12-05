/**
 * PS2-style post pipeline.
 *
 * The scene renders into a low-resolution render target (chunky pixels),
 * then a fullscreen pass upscales it with NEAREST sampling and applies
 * per-channel color quantization + an ordered 4x4 Bayer dither — the
 * banding signature of 6th-gen console hardware.
 */
import * as THREE from 'three';

const BAYER = [
  0, 8, 2, 10,
  12, 4, 14, 6,
  3, 11, 1, 9,
  15, 7, 13, 5,
];

const vert = /* glsl */ `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = vec4(position.xy, 0.0, 1.0);
  }
`;

const frag = /* glsl */ `
  precision highp float;
  uniform sampler2D tDiffuse;
  uniform vec2 uResolution;   // render-target (low) resolution
  uniform float uLevels;      // quantization steps per channel
  varying vec2 vUv;

  float bayer4(vec2 p) {
    int x = int(mod(p.x, 4.0));
    int y = int(mod(p.y, 4.0));
    int idx = y * 4 + x;
    float m[16];
    m[0]=0.0;  m[1]=8.0;  m[2]=2.0;  m[3]=10.0;
    m[4]=12.0; m[5]=4.0;  m[6]=14.0; m[7]=6.0;
    m[8]=3.0;  m[9]=11.0; m[10]=1.0; m[11]=9.0;
    m[12]=15.0;m[13]=7.0; m[14]=13.0;m[15]=5.0;
    for (int i = 0; i < 16; i++) {
      if (i == idx) return m[i] / 16.0;
    }
    return 0.0;
  }

  void main() {
    // nearest-sample the low-res target => big console pixels
    vec2 pixel = floor(vUv * uResolution) + 0.5;
    vec2 uv = pixel / uResolution;
    vec4 c = texture2D(tDiffuse, vUv);

    if (c.a < 0.01) { gl_FragColor = vec4(0.0); return; }

    float d = (bayer4(gl_FragCoord.xy) - 0.5) / uLevels;
    vec3 col = floor(c.rgb * uLevels + 0.5 + d) / uLevels;
    gl_FragColor = vec4(col, 1.0);
  }
`;

export function createPs2Post(renderer) {
  const size = renderer.getDrawingBufferSize(new THREE.Vector2());
  const rt = new THREE.WebGLRenderTarget(Math.max(2, size.x), Math.max(2, size.y), {
    minFilter: THREE.NearestFilter,
    magFilter: THREE.NearestFilter,
    format: THREE.RGBAFormat,
    type: THREE.UnsignedByteType,
    depthBuffer: true,
    stencilBuffer: false,
    generateMipmaps: false,
  });
  rt.texture.colorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const material = new THREE.ShaderMaterial({
    uniforms: {
      tDiffuse: { value: rt.texture },
      uResolution: { value: new THREE.Vector2(size.x, size.y) },
      uLevels: { value: 32.0 },
    },
    vertexShader: vert,
    fragmentShader: frag,
    transparent: true,
    depthTest: false,
    depthWrite: false,
  });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material);
  quad.frustumCulled = false;
  scene.add(quad);

  function setSize(w, h) {
    rt.setSize(Math.max(2, w), Math.max(2, h));
    material.uniforms.uResolution.value.set(Math.max(2, w), Math.max(2, h));
  }

  function renderLow(renderFn) {
    // 1) render the scene(s) into the low-res target
    renderer.setRenderTarget(rt);
    renderer.setClearColor(0x000000, 0);
    renderer.clear(true, true, true);
    renderFn(rt);
    // 2) upscale + dither to the screen — explicitly restore the full
    //    viewport: setRenderTarget(null) would otherwise keep whatever
    //    per-panel viewport the last render call left behind
    renderer.setRenderTarget(null);
    const size = renderer.getDrawingBufferSize(new THREE.Vector2());
    renderer.setViewport(0, 0, size.x, size.y);
    renderer.setScissor(0, 0, size.x, size.y);
    renderer.setScissorTest(false);
    renderer.render(scene, cam);
  }

  function dispose() {
    rt.dispose();
    material.dispose();
    quad.geometry.dispose();
  }

  return { renderLow, setSize, dispose, rt };
}
