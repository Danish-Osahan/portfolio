import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';

export type PlanetHandle = {
  setProgress: (t: number) => void;
  setCollected: (ids: string[]) => void;
  focus: (id: string | null) => void;
  destroy: () => void;
  project: (id: string) => { x: number; y: number; visible: boolean } | null;
};

type Opts = {
  canvas: HTMLCanvasElement;
  reduced: boolean;
  mobile: boolean;
  onPick: (id: string) => void;
  onReady: () => void;
  onLabels?: (labels: Record<string, { x: number; y: number; visible: boolean }>) => void;
};

const IDS = ['profinwealth', 'wysely', 'medsaver', 'snackjam', 'promptinjection', 'threads', 'ycdir'];

// palette targets for night (linear-ish hex in sRGB; THREE.Color converts)
const NIGHT_TINT: Record<string, string> = {
  ground0: '#2C6A68', ground1: '#275F5E', ground2: '#327472', ground3: '#235756',
  path: '#4E8A82', path_edge: '#3E756F', water: '#1E4E63', water_edge: '#3C7A78',
  cloud: '#3A4C66',
};
const GLOW = new Set(['glass', 'lamp_glow', 'cross', 'signbg', 'signbg2', 'tag', 'truckglass', 'yc', 'gold', 'gold2', 'signtext']);

export function createPlanet(opts: Opts): PlanetHandle {
  const { canvas } = opts;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, opts.mobile ? 1.75 : 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(opts.mobile ? 40 : 50, 1, 0.1, 100);
  const planet = new THREE.Group();
  scene.add(planet);

  const hemi = new THREE.HemisphereLight(0xffffff, 0x886655, 1.0);
  const key = new THREE.DirectionalLight(0xffffff, 2.6);
  key.position.set(-4, 6, 6);
  const fill = new THREE.DirectionalLight(0xffffff, 0.7);
  fill.position.set(6, 2, -4);
  scene.add(hemi, key, fill);

  const dayHemiSky = new THREE.Color('#FFE2CC'), dayHemiGround = new THREE.Color('#8A6A55');
  const nightHemiSky = new THREE.Color('#3A5A8A'), nightHemiGround = new THREE.Color('#0E2430');
  const dayKey = new THREE.Color('#FFD9B8'), nightKey = new THREE.Color('#9FBDF0');
  const dayFill = new THREE.Color('#FFCDB3'), nightFill = new THREE.Color('#FFB877');

  type MatRec = { m: THREE.MeshStandardMaterial; day: THREE.Color; night: THREE.Color | null; glow: boolean; baseEmit: number; name: string };
  const mats: MatRec[] = [];
  const coins: Record<string, THREE.Object3D> = {};
  const lms: Record<string, THREE.Object3D> = {};
  let clouds: THREE.Object3D | null = null;
  const beacons = new THREE.Group();
  planet.add(beacons);
  const beaconMats: THREE.MeshBasicMaterial[] = [];

  let progress = 0;
  let focusId: string | null = null;
  let disposed = false;
  let ready = false;

  const draco = new DRACOLoader();
  draco.setDecoderPath('/draco/');
  const loader = new GLTFLoader();
  loader.setDRACOLoader(draco);
  loader.load('/models/pocket-planet.glb', (gltf) => {
    if (disposed) return;
    const root = gltf.scene;
    root.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      const list = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      const out = list.map((mm) => {
        const src = mm as THREE.MeshStandardMaterial;
        const m = src.clone();
        const hasVC = !!mesh.geometry.getAttribute('color');
        m.vertexColors = hasVC;
        m.name = src.name;
        const rec: MatRec = { m, day: m.color.clone(), night: NIGHT_TINT[src.name] ? new THREE.Color(NIGHT_TINT[src.name]) : null, glow: GLOW.has(src.name), baseEmit: m.emissiveIntensity, name: src.name };
        if (rec.glow) {
          // windows and signs glow warm at night
          if (src.name === 'glass' || src.name === 'truckglass') { m.emissive = new THREE.Color('#FFC978'); }
          else if (m.emissive.getHex() === 0) { m.emissive = m.color.clone(); }
          m.emissiveIntensity = 0;
        }
        if (src.name === 'pi_a' || src.name === 'pi_b') { m.emissiveIntensity = 1.2; }
        mats.push(rec);
        return m;
      });
      mesh.material = Array.isArray(mesh.material) ? out : out[0];
    });
    for (const child of [...root.children]) {
      const n = child.name;
      if (n.startsWith('coin_')) coins[n.slice(5)] = child;
      if (n.startsWith('lm_')) lms[n.slice(3)] = child;
      if (n === 'clouds') clouds = child;
      planet.add(child);
    }
    // beacons: one beam per landmark, from its surface outward
    for (const id of IDS) {
      const lm = lms[id];
      if (!lm) continue;
      const box = new THREE.Box3().setFromObject(lm);
      const c = box.getCenter(new THREE.Vector3());
      const dir = c.clone().normalize();
      const beamMat = new THREE.MeshBasicMaterial({ color: '#FFE3A8', transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide });
      const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.03, 3.0, 14, 1, true), beamMat);
      beam.position.copy(dir.clone().multiplyScalar(3.0 + 1.5));
      beam.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
      beacons.add(beam);
      beaconMats.push(beamMat);
      const orbMat = new THREE.MeshBasicMaterial({ color: '#FFF1CC', transparent: true, opacity: 0 });
      const orb = new THREE.Mesh(new THREE.SphereGeometry(0.09, 12, 10), orbMat);
      orbMat.userData.orb = true;
      orb.position.copy(dir.clone().multiplyScalar(3.05));
      beacons.add(orb);
      beaconMats.push(orbMat);
    }
    applyProgress();
    ready = true;
    resize();
    opts.onReady();
  });

  function applyProgress() {
    const t = progress;
    hemi.color.copy(dayHemiSky).lerp(nightHemiSky, t);
    hemi.groundColor.copy(dayHemiGround).lerp(nightHemiGround, t);
    hemi.intensity = 1.0 - 0.35 * t;
    key.color.copy(dayKey).lerp(nightKey, t);
    key.intensity = 2.6 - 1.3 * t;
    fill.color.copy(dayFill).lerp(nightFill, t);
    fill.intensity = 0.7 - 0.3 * t;
    renderer.toneMappingExposure = 1.05 - 0.1 * t;
    for (const r of mats) {
      if (r.night) r.m.color.copy(r.day).lerp(r.night, t);
      if (r.glow) r.m.emissiveIntensity = 0.05 + t * (r.name === 'glass' || r.name === 'truckglass' ? 1.6 : 1.1);
    }
    const b = Math.max(0, (t - 0.92) / 0.08);
    for (const m of beaconMats) m.opacity = b * (m.userData.orb ? 0.95 : 0.22);
    beacons.visible = b > 0.001;
  }

  // interaction state
  const rot = new THREE.Quaternion();
  let velX = 0, velY = 0; // angular velocities
  let dragging = false, moved = 0, lastX = 0, lastY = 0, downT = 0;
  let idleT = 0;
  const pointers = new Map<number, { x: number; y: number }>();

  const onDown = (e: PointerEvent) => {
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pointers.size > 1) return;
    dragging = true; moved = 0; lastX = e.clientX; lastY = e.clientY; downT = performance.now();
    velX = 0; velY = 0;
    canvas.setPointerCapture?.(e.pointerId);
  };
  const onMove = (e: PointerEvent) => {
    if (!dragging) return;
    const dx = e.clientX - lastX, dy = e.clientY - lastY;
    lastX = e.clientX; lastY = e.clientY;
    moved += Math.abs(dx) + Math.abs(dy);
    const k = 0.006;
    rotateBy(dx * k, dy * k);
    velY = dx * k; velX = dy * k;
    idleT = 0;
  };
  const onUp = (e: PointerEvent) => {
    pointers.delete(e.pointerId);
    if (!dragging) return;
    dragging = false;
    if (moved < 7 && performance.now() - downT < 600) pick(e);
  };
  function rotateBy(ax: number, ay: number) {
    const qy = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), ax);
    const qx = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), ay);
    rot.premultiply(qy).premultiply(qx);
  }
  const ray = new THREE.Raycaster();
  function pick(e: PointerEvent) {
    const rect = canvas.getBoundingClientRect();
    const ndc = new THREE.Vector2(((e.clientX - rect.left) / rect.width) * 2 - 1, -((e.clientY - rect.top) / rect.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const targets: THREE.Object3D[] = [];
    for (const id of IDS) { if (lms[id]) targets.push(lms[id]); if (coins[id]) targets.push(coins[id]); }
    const hits = ray.intersectObjects(targets, true);
    if (!hits.length) return;
    let o: THREE.Object3D | null = hits[0].object;
    while (o && !/^(lm_|coin_)/.test(o.name)) o = o.parent;
    if (!o) return;
    opts.onPick(o.name.replace(/^(lm_|coin_)/, ''));
  }
  canvas.addEventListener('pointerdown', onDown);
  canvas.addEventListener('pointermove', onMove);
  canvas.addEventListener('pointerup', onUp);
  canvas.addEventListener('pointercancel', onUp);

  function resize() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    const mobile = w < 760;
    if (mobile) {
      camera.fov = 40;
      camera.position.set(0, 0.9, 33.5);
      camera.lookAt(0, 2.3, 0);
      // shift planet down in frame: move camera target up
    } else {
      camera.fov = 25.4;
      camera.position.set(0, 1.2, 31.0);
      camera.lookAt(-3.5, -0.1, 0);
    }
    camera.updateProjectionMatrix();
  }
  const ro = new ResizeObserver(resize);
  ro.observe(canvas);
  resize();

  // initial orientation: match the Blender hero (identity)
  let last = performance.now();
  let visible = true;
  const io = new IntersectionObserver((es) => { visible = es[0].isIntersecting; });
  io.observe(canvas);

  const tmpV = new THREE.Vector3();
  function labelPositions() {
    if (!opts.onLabels || !ready) return;
    const rect = canvas.getBoundingClientRect();
    const out: Record<string, { x: number; y: number; visible: boolean }> = {};
    for (const id of IDS) {
      const lm = lms[id];
      if (!lm) continue;
      const box = new THREE.Box3().setFromObject(lm);
      box.getCenter(tmpV);
      const dir = tmpV.clone().normalize();
      const p = dir.multiplyScalar(Math.max(tmpV.length(), 3.0) + 0.9);
      // world position
      const wp = lm.localToWorld(p.clone().applyMatrix4(lm.matrixWorld.clone().invert()));
      const facing = wp.clone().normalize().dot(camera.position.clone().normalize());
      wp.project(camera);
      out[id] = { x: (wp.x * 0.5 + 0.5) * rect.width, y: (-wp.y * 0.5 + 0.5) * rect.height, visible: facing > 0.35 && wp.z < 1 };
    }
    opts.onLabels(out);
  }

  function frame(now: number) {
    if (disposed) return;
    requestAnimationFrame(frame);
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    if (!visible || !ready) return;
    if (!dragging) {
      if (Math.abs(velX) > 0.00005 || Math.abs(velY) > 0.00005) {
        rotateBy(velY, velX);
        const damp = Math.pow(0.94, dt * 60);
        velX *= damp; velY *= damp;
      } else if (!opts.reduced) {
        idleT += dt;
        if (idleT > 2.5 && !focusId) rotateBy(dt * 0.06, 0);
      }
    }
    planet.quaternion.copy(rot);
    if (clouds && !opts.reduced) clouds.rotation.y += dt * 0.035;
    // coin bob
    if (!opts.reduced) {
      const s = 1 + Math.sin(now / 400) * 0.06;
      for (const id of IDS) if (coins[id] && coins[id].visible) coins[id].scale.setScalar(s);
    }
    // glitch on prompt injection slices
    if (!opts.reduced) {
      const g = Math.sin(now / 90) * Math.sin(now / 37);
      for (const r of mats) {
        if (r.name === 'pi_a' || r.name === 'pi_b') r.m.emissiveIntensity = 1.0 + Math.max(0, g) * 1.8 + progress * 0.8;
      }
    }
    labelPositions();
    renderer.render(scene, camera);
  }
  requestAnimationFrame(frame);

  return {
    setProgress(t) { progress = Math.max(0, Math.min(1, t)); applyProgress(); },
    setCollected(ids) { for (const id of IDS) if (coins[id]) coins[id].visible = !ids.includes(id); },
    focus(id) { focusId = id; },
    project() { return null; },
    destroy() {
      disposed = true;
      ro.disconnect(); io.disconnect();
      canvas.removeEventListener('pointerdown', onDown);
      canvas.removeEventListener('pointermove', onMove);
      canvas.removeEventListener('pointerup', onUp);
      canvas.removeEventListener('pointercancel', onUp);
      renderer.dispose();
      draco.dispose();
    },
  };
}
