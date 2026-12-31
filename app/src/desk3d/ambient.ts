// The air in the room: a soft beam under the lamp, dust turning in it, steam off the chai.
// All of it moves in shaders from one time uniform, so a frame costs three draw calls and no CPU work.
import * as THREE from 'three';

const DUST_V = /* glsl */ `
uniform float uTime, uScale;
attribute vec4 seed;
varying float vA;
void main() {
  vec3 p = position;
  float t = uTime * (0.25 + seed.x * 0.35);
  p += vec3(sin(t + seed.y * 6.28), sin(t * 0.7 + seed.z * 6.28) * 0.6, cos(t * 0.9 + seed.w * 6.28)) * (0.012 + seed.x * 0.018);
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * mv;
  gl_PointSize = max(1.5, (0.0009 + seed.w * 0.0016) * uScale / -mv.z); // metres to pixels; never under a pixel, or it sparkles
  // a mote only shows while it turns its face to the light
  vA = (0.35 + 0.65 * pow(0.5 + 0.5 * sin(uTime * (0.6 + seed.z) + seed.y * 40.0), 3.0)) * seed.x;
}`;
const DUST_F = /* glsl */ `
uniform float uLevel;
varying float vA;
void main() {
  float d = length(gl_PointCoord - 0.5);
  float a = smoothstep(0.5, 0.0, d) * vA * uLevel;
  gl_FragColor = vec4(vec3(1.0, 0.86, 0.66) * a, a);
}`;

const BEAM_V = /* glsl */ `
varying float vH, vY; varying vec3 vN, vV;
void main() {
  vH = uv.y;
  vec4 w = modelMatrix * vec4(position, 1.0); vY = w.y;
  vN = normalize(mat3(modelMatrix) * normal); vV = normalize(cameraPosition - w.xyz);
  gl_Position = projectionMatrix * viewMatrix * w;
}`;
const BEAM_F = /* glsl */ `
uniform float uLevel;
varying float vH, vY; varying vec3 vN, vV;
void main() {
  float face = pow(abs(dot(vN, vV)), 1.6);            // thick in the middle, gone at the edges
  float a = face * smoothstep(1.0, 0.72, vH) * smoothstep(0.0, 0.14, vY) * 0.05 * uLevel;  // fades at the shade and into the desk
  gl_FragColor = vec4(vec3(1.0, 0.82, 0.58) * a, a);
}`;

const STEAM_V = /* glsl */ `
varying vec2 vUv;
void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const STEAM_F = /* glsl */ `
uniform float uTime, uSeed, uLevel;
varying vec2 vUv;
float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
void main() {
  vec2 uv = vUv;
  float t = uTime * 0.35 + uSeed;
  uv.x += (n(vec2(uv.y * 3.0 - t, uSeed)) - 0.5) * 0.5 * uv.y;  // the wisp leans and curls as it rises
  float wisp = n(vec2(uv.x * 4.0, uv.y * 2.5 - t * 1.6)) * n(vec2(uv.x * 9.0 + 3.0, uv.y * 5.0 - t * 2.4));
  float shape = smoothstep(0.5, 0.15, abs(uv.x - 0.5)) * smoothstep(0.0, 0.12, uv.y) * smoothstep(1.0, 0.35, uv.y);
  float a = smoothstep(0.12, 0.5, wisp) * shape * 0.28 * uLevel;
  gl_FragColor = vec4(vec3(0.92) * a, a);
}`;

// Rain on the window. The city behind is out of focus; each drop is a little lens that shows it sharp and upside down.
// Two kinds of water: beads that sit still, and drops that slide down in fits and starts leaving a wet trail.
const RAIN_V = /* glsl */ `
varying vec2 vUv;
void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const RAIN_F = /* glsl */ `
uniform sampler2D map; uniform float uTime, uAspect;
varying vec2 vUv;
float h(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 15731.743); }
// beads: one per cell at most, sitting still
vec3 beads(vec2 uv, float cells) {
  vec2 g = uv * vec2(cells, cells * uAspect), id = floor(g), f = fract(g) - 0.5;
  float n = h(id); if (n < 0.45) return vec3(0.0);
  vec2 c = (vec2(h(id + 3.1), h(id + 7.7)) - 0.5) * 0.5;
  float r = 0.12 + 0.2 * h(id + 1.9), d = length(f - c);
  float m = smoothstep(r, r * 0.55, d);
  return vec3((f - c) * m / cells, m);
}
// runners: a drop per column, stopping and going, with a trail above it
vec3 runners(vec2 uv, float cols, float t) {
  float col = floor(uv.x * cols), n = h(vec2(col, 2.0));
  if (n < 0.35) return vec3(0.0);
  float x = (col + 0.5 + (h(vec2(col, 5.0)) - 0.5) * 0.5) / cols;
  float speed = 0.05 + 0.08 * n, ph = t * speed + n * 9.0;
  float y = 1.0 - fract(ph + 0.12 * sin(ph * 6.2831 * 2.0) * 0.15);   // falls, with a hitch now and then
  vec2 p = (uv - vec2(x, y)) * vec2(cols, cols * uAspect * 0.5);
  float d = length(p * vec2(1.0, 1.4)), m = smoothstep(0.42, 0.25, d);
  float trail = smoothstep(0.12, 0.0, abs(p.x)) * step(0.0, p.y) * smoothstep(5.0, 0.0, p.y) * 0.5;
  return vec3(p / cols * m * 0.6, max(m, trail * 0.35));
}
void main() {
  vec2 uv = vUv;
  vec3 a = beads(uv, 34.0), b = beads(uv + 0.37, 61.0), r = runners(uv, 22.0, uTime);
  vec2 off = a.xy * 1.4 + b.xy * 1.2 + r.xy * 2.4;
  float m = clamp(a.z + b.z * 0.8 + r.z, 0.0, 1.0);
  vec3 blur = texture2D(map, uv, 3.2).rgb;
  vec3 sharp = texture2D(map, uv - off * 6.0, 0.0).rgb;   // the lens flips what is behind it
  vec3 col = mix(blur * 0.82, sharp * 1.05, m);
  col += vec3(0.6, 0.7, 0.85) * smoothstep(0.6, 1.0, m) * max(0.0, -off.y * 260.0) * 0.12; // a glint on each drop's top
  gl_FragColor = vec4(col, 1.0);
}`;

export type Ambient = { update: (t: number, lampLevel: number, camera: THREE.Camera) => void; resize: (bufferH: number, fov: number) => void; dispose: () => void };

export function createAmbient(scene: THREE.Scene, lamp: THREE.SpotLight, chai: THREE.Object3D | undefined, mobile: boolean, glass?: THREE.Mesh): Ambient {
  const add = { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, transparent: true, depthWrite: false } as const;
  const apex = lamp.position.clone(), aim = lamp.target.position.clone();
  const axis = aim.clone().sub(apex), L = axis.length() * 1.05; axis.normalize();
  const ang = lamp.angle * 0.62, R = Math.tan(ang) * L;
  const toAxis = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, -1, 0), axis);

  // beam: an open cone from the shade to the desk
  const cone = new THREE.ConeGeometry(R, L, 40, 1, true).translate(0, -L / 2, 0);
  const beamU = { uLevel: { value: 1 } };
  const beam = new THREE.Mesh(cone, new THREE.ShaderMaterial({ ...add, uniforms: beamU, vertexShader: BEAM_V, fragmentShader: BEAM_F, side: THREE.DoubleSide }));
  beam.position.copy(apex); beam.quaternion.copy(toAxis); beam.renderOrder = 2;

  // dust: points scattered through the same cone
  const count = mobile ? 90 : 200, pos = new Float32Array(count * 3), seed = new Float32Array(count * 4);
  const v = new THREE.Vector3();
  for (let i = 0; i < count; i++) {
    const h = 0.12 + Math.random() * 0.88, r = Math.sqrt(Math.random()) * Math.tan(ang) * h * L * 0.9, a = Math.random() * Math.PI * 2;
    v.set(Math.cos(a) * r, -h * L, Math.sin(a) * r).applyQuaternion(toAxis).add(apex);
    if (v.y < 0.01) v.y = 0.01 + Math.random() * 0.05;
    v.toArray(pos, i * 3);
    seed.set([Math.random(), Math.random(), Math.random(), Math.random()], i * 4);
  }
  const dg = new THREE.BufferGeometry();
  dg.setAttribute('position', new THREE.BufferAttribute(pos, 3)); dg.setAttribute('seed', new THREE.BufferAttribute(seed, 4));
  const dustU = { uTime: { value: 0 }, uScale: { value: 400 }, uLevel: { value: 1 } };
  const dust = new THREE.Points(dg, new THREE.ShaderMaterial({ ...add, uniforms: dustU, vertexShader: DUST_V, fragmentShader: DUST_F }));
  dust.frustumCulled = false; dust.renderOrder = 3;

  // steam: three soft cards over the glass, each turned to the camera
  const steam: THREE.Mesh[] = [];
  let top = 0.09;
  if (chai) {
    const b = new THREE.Box3().setFromObject(chai); top = b.max.y - chai.position.y;
    for (let i = 0; i < 3; i++) {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(0.045, 0.13).translate(0, 0.065, 0),
        new THREE.ShaderMaterial({ ...add, uniforms: { uTime: dustU.uTime, uSeed: { value: i * 7.3 }, uLevel: { value: 1 } }, vertexShader: STEAM_V, fragmentShader: STEAM_F }));
      m.renderOrder = 4; steam.push(m); scene.add(m);
    }
  }
  scene.add(beam, dust);
  let rainMat: THREE.ShaderMaterial | null = null;
  if (glass) {
    const src = glass.material as THREE.MeshStandardMaterial, map = src.emissiveMap ?? src.map;
    glass.geometry.computeBoundingBox(); const sz = glass.geometry.boundingBox!.getSize(new THREE.Vector3());
    const dims = [sz.x, sz.y, sz.z].sort((p, q) => q - p); // tall side, wide side
    if (map) {
      map.generateMipmaps = true; map.minFilter = THREE.LinearMipmapLinearFilter; map.needsUpdate = true;
      rainMat = new THREE.ShaderMaterial({ uniforms: { map: { value: map }, uTime: dustU.uTime, uAspect: { value: dims[0] / dims[1] } }, vertexShader: RAIN_V, fragmentShader: RAIN_F });
      glass.material = rainMat;
    }
  }
  const up = new THREE.Vector3(0, 1, 0), cu = new THREE.Vector3();

  return {
    update(t, lampLevel, camera) {
      dustU.uTime.value = t; dustU.uLevel.value = lampLevel; beamU.uLevel.value = lampLevel;
      if (!chai) return;
      // steam only while the glass stands up; knock it over and it stops
      cu.set(0, 1, 0).applyQuaternion(chai.quaternion);
      const upright = cu.dot(up) > 0.92 ? 1 : 0;
      steam.forEach((m, i) => {
        m.position.copy(chai.position).add(v.set((i - 1) * 0.008, top - 0.004, (i % 2) * 0.006));
        m.quaternion.copy(camera.quaternion);
        const u = (m.material as THREE.ShaderMaterial).uniforms.uLevel;
        u.value += (upright - u.value) * 0.1;
        m.visible = u.value > 0.01;
      });
    },
    resize(h, fov) { dustU.uScale.value = h / (2 * Math.tan(THREE.MathUtils.degToRad(fov) / 2)); },
    dispose() {
      rainMat?.dispose(); cone.dispose(); dg.dispose(); (beam.material as THREE.Material).dispose(); (dust.material as THREE.Material).dispose();
      steam.forEach((m) => { m.geometry.dispose(); (m.material as THREE.Material).dispose(); });
    },
  };
}
