import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';

export type Label = { x: number; y: number; visible: boolean };
export type ViewState = {
  /** section key: 'hero' | project id | 'experience' | 'skills' | 'about' | 'contact' */
  key: string;
  /** 0..1 progress inside the section */
  local: number;
  /** neighbouring key and blend 0..1 toward it (for camera flights) */
  next: string;
  blend: number;
};

export type WorldHandle = {
  setView: (v: ViewState) => void;
  setCollected: (ids: string[]) => void;
  setActive: (id: string | null) => void;
  spin: () => void;
  destroy: () => void;
};

type Opts = {
  canvas: HTMLCanvasElement;
  reduced: boolean;
  mobile: boolean;
  onPick: (id: string) => void;
  onHover?: (id: string | null) => void;
  onReady: () => void;
  onLabels?: (labels: Record<string, Label>) => void;
  onAnchors?: (a: Record<string, Label>) => void;
};

export const IDS = ['profinwealth', 'wysely', 'medsaver', 'snackjam', 'promptinjection', 'threads', 'ycdir'];

const GLOW = new Set(['glass', 'lamp_glow', 'cross', 'signbg', 'signbg2', 'tag', 'truckglass', 'yc', 'gold', 'gold2', 'signtext']);

const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const smooth = (x: number) => { x = clamp(x); return x * x * (3 - 2 * x); };
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

type Anchor = { c: THREE.Vector3; n: THREE.Vector3; size: number; top: THREE.Vector3 };

export function createWorld(opts: Opts): WorldHandle {
  const { canvas } = opts;
  const mobile = () => canvas.clientWidth < 760;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, opts.mobile ? 1.6 : 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.18;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 0.05, 200);

  // ---------- deep space lighting: warm key sun, cool rim, soft fill ----------
  const hemi = new THREE.HemisphereLight(0x8f9cff, 0x1a1430, 0.55);
  const key = new THREE.DirectionalLight(new THREE.Color('#FFD2A0'), 3.8);
  key.position.set(-6, 4.5, 6.5);
  const rim = new THREE.DirectionalLight(new THREE.Color('#6E9EFF'), 3.2);
  rim.position.set(7, 2.5, -3.5);
  const fill = new THREE.DirectionalLight(new THREE.Color('#8C9EFF'), 0.35);
  fill.position.set(1.5, -2, 7);
  scene.add(hemi, key, rim, fill);

  const planet = new THREE.Group();
  scene.add(planet);

  type MatRec = { m: THREE.MeshStandardMaterial; glow: boolean; name: string; base: THREE.Color };
  const mats: MatRec[] = [];
  const coins: Record<string, THREE.Object3D> = {};
  const lms: Record<string, THREE.Object3D> = {};
  const anchors: Record<string, Anchor> = {};
  let clouds: THREE.Object3D | null = null;
  let planetReady = false;
  let disposed = false;

  const draco = new DRACOLoader();
  draco.setDecoderPath('/draco/');
  const loader = new GLTFLoader();
  loader.setDRACOLoader(draco);

  // ---------- atmosphere glow ----------
  const atmoMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.BackSide,
    uniforms: { uColor: { value: new THREE.Color('#6FA8FF') }, uColor2: { value: new THREE.Color('#9A7BFF') }, uStrength: { value: 1.5 } },
    vertexShader: 'varying vec3 vN; varying vec3 vP; void main(){ vN = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position,1.0); vP = mv.xyz; gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'varying vec3 vN; varying vec3 vP; uniform vec3 uColor; uniform vec3 uColor2; uniform float uStrength; void main(){ vec3 v = normalize(-vP); float f = pow(clamp(dot(v, -vN), 0.0, 1.0), 2.6); float sun = clamp(vN.x * -0.5 + 0.6, 0.0, 1.0); vec3 c = mix(uColor2, uColor, sun); gl_FragColor = vec4(c * f * uStrength * 1.6, f); }',
  });
  const atmo = new THREE.Mesh(new THREE.SphereGeometry(3.32, 64, 40), atmoMat);
  planet.add(atmo);
  // outer halo
  const haloMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { uColor: { value: new THREE.Color('#5C7CFF') } },
    vertexShader: 'varying vec3 vN; varying vec3 vP; void main(){ vN = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position,1.0); vP = mv.xyz; gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'varying vec3 vN; varying vec3 vP; uniform vec3 uColor; void main(){ vec3 v = normalize(-vP); float f = pow(1.0 - abs(dot(v, vN)), 3.0); gl_FragColor = vec4(uColor * f * 0.55, f); }',
  });
  const halo = new THREE.Mesh(new THREE.SphereGeometry(3.75, 48, 32), haloMat);
  planet.add(halo);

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
        m.vertexColors = !!mesh.geometry.getAttribute('color');
        m.name = src.name;
        const glow = GLOW.has(src.name);
        if (glow) {
          if (src.name === 'glass' || src.name === 'truckglass') m.emissive = new THREE.Color('#FFC978');
          else if (m.emissive.getHex() === 0) m.emissive = m.color.clone();
        }
        if (src.name === 'pi_a' || src.name === 'pi_b') m.emissiveIntensity = 1.4;
        if (src.name === 'cloud') { m.transparent = true; m.opacity = 0.92; m.depthWrite = false; }
        mats.push({ m, glow, name: src.name, base: m.color.clone() });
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
    for (const id of IDS) {
      const lm = lms[id];
      if (!lm) continue;
      const box = new THREE.Box3().setFromObject(lm);
      const c = box.getCenter(new THREE.Vector3());
      const size = box.getSize(new THREE.Vector3()).length();
      const n = c.clone().normalize();
      anchors[id] = { c, n, size, top: c.clone().add(n.clone().multiplyScalar(0.6)) };
      lm.userData.base = lm.position.clone();
    }
    buildWalkers();
    buildSparkles();
    applyLights();
    planetReady = true;
    resize();
    opts.onReady();
  });

  // ---------- tiny walkers on the paths ----------
  const walkers: { g: THREE.Group; axis: THREE.Vector3; r: number; speed: number; phase: number; legs: THREE.Object3D[] }[] = [];
  function person(shirt: string) {
    const g = new THREE.Group();
    const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.035, 0.06, 3, 8), new THREE.MeshStandardMaterial({ color: shirt, roughness: 0.7 }));
    body.position.y = 0.075;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.03, 10, 8), new THREE.MeshStandardMaterial({ color: '#E8B894', roughness: 0.6 }));
    head.position.y = 0.15;
    const legs: THREE.Object3D[] = [];
    for (const s of [-1, 1]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.022, 0.05, 0.024), new THREE.MeshStandardMaterial({ color: '#2B2F4A', roughness: 0.8 }));
      leg.position.set(s * 0.016, 0.025, 0);
      g.add(leg); legs.push(leg);
    }
    g.add(body, head);
    return { g, legs };
  }
  function buildWalkers() {
    const shirts = ['#E0B15A', '#C8704F', '#7A6A9A', '#3F8A84', '#D98C7A'];
    const routes: [string, number][] = [['medsaver', 0.0], ['snackjam', 1.3], ['wysely', 2.2], ['threads', 0.7], ['ycdir', 1.9]];
    routes.forEach(([id, ph], i) => {
      const a = anchors[id];
      if (!a) return;
      const { g, legs } = person(shirts[i % shirts.length]);
      planet.add(g);
      // walk around an axis perpendicular to the landmark normal
      const axis = new THREE.Vector3(0, 1, 0).cross(a.n).normalize();
      if (axis.lengthSq() < 0.1) axis.set(1, 0, 0);
      walkers.push({ g, axis, r: a.c.length() - 0.02, speed: 0.05 + i * 0.012, phase: ph, legs });
      g.userData.base = a.n.clone();
    });
  }

  // ---------- coin sparkles ----------
  let sparkles: THREE.Points | null = null;
  const sparkleData: { id: string; off: THREE.Vector3 }[] = [];
  function buildSparkles() {
    const n = IDS.length * 3;
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
    geo.setAttribute('aPhase', new THREE.BufferAttribute(new Float32Array(n).map(() => Math.random() * 6.28), 1));
    const mat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uTime: { value: 0 }, uScale: { value: renderer.getPixelRatio() } },
      vertexShader: 'attribute float aPhase; uniform float uTime; uniform float uScale; varying float vA; void main(){ vec4 mv = modelViewMatrix * vec4(position,1.0); float tw = 0.5 + 0.5 * sin(uTime * 3.0 + aPhase * 4.0); vA = tw; gl_PointSize = (3.0 + 5.0 * tw) * uScale * (20.0 / -mv.z); gl_Position = projectionMatrix * mv; }',
      fragmentShader: 'varying float vA; void main(){ vec2 p = gl_PointCoord - 0.5; float d = abs(p.x) + abs(p.y); float a = smoothstep(0.5, 0.0, d) * vA; gl_FragColor = vec4(1.0, 0.86, 0.55, a); }',
    });
    sparkles = new THREE.Points(geo, mat);
    sparkles.frustumCulled = false;
    planet.add(sparkles);
    for (const id of IDS) for (let k = 0; k < 3; k++) sparkleData.push({ id, off: new THREE.Vector3((Math.random() - 0.5) * 0.3, (Math.random() - 0.5) * 0.3, (Math.random() - 0.5) * 0.3) });
  }

  // ---------- hologram ----------
  const holo = new THREE.Group();
  planet.add(holo);
  const holoMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.NormalBlending,
    uniforms: { uMap: { value: null }, uTime: { value: 0 }, uOpacity: { value: 0 }, uAspect: { value: 0.5 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: [
      'uniform sampler2D uMap; uniform float uTime; uniform float uOpacity; uniform float uAspect; varying vec2 vUv;',
      'float rr(vec2 p, vec2 b, float r){ vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }',
      'void main(){',
      '  vec2 p = (vUv - 0.5) * vec2(uAspect, 1.0);',
      '  float d = rr(p, vec2(uAspect, 1.0) * 0.5, 0.06);',
      '  float inside = 1.0 - smoothstep(-0.004, 0.004, d);',
      '  float border = smoothstep(0.02, 0.0, abs(d)) ;',
      '  vec3 tex = texture2D(uMap, vUv).rgb;',
      '  float lum = dot(tex, vec3(0.299, 0.587, 0.114));',
      '  vec3 tint = mix(vec3(0.42, 0.92, 1.0), vec3(1.0, 0.80, 0.46), smoothstep(0.0, 1.0, vUv.y) * 0.55);',
      '  float scan = 0.78 + 0.22 * sin(vUv.y * 520.0 - uTime * 7.0);',
      '  float sweep = smoothstep(0.08, 0.0, abs(fract(vUv.y - uTime * 0.18) - 0.5) - 0.42) * 0.0;',
      '  float flick = 0.94 + 0.06 * sin(uTime * 23.0) * sin(uTime * 7.3);',
      '  vec3 col = (tex * 1.35 + tint * (0.10 + lum * 0.25)) * scan * flick;',
      '  col += tint * border * 1.4;',
      '  float a = inside * (0.86 + lum * 0.14) + border * 0.95;',
      '  gl_FragColor = vec4(col, a * uOpacity);',
      '}',
    ].join('\n'),
  });
  const holoPlane = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), holoMat);
  holo.add(holoPlane);
  const coneMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    uniforms: { uOpacity: { value: 0 }, uColor: { value: new THREE.Color('#8FD8FF') } },
    vertexShader: 'varying vec2 vUv; varying vec3 vN; varying vec3 vP; void main(){ vUv = uv; vN = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position,1.0); vP = mv.xyz; gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'uniform float uOpacity; uniform vec3 uColor; varying vec2 vUv; varying vec3 vN; varying vec3 vP; void main(){ float v = normalize(-vP).z; float edge = pow(abs(v), 1.6); float a = (1.0 - vUv.y) * 0.55 * (0.35 + 0.65 * (1.0 - edge)); gl_FragColor = vec4(uColor * a * 1.2, a * uOpacity); }',
  });
  const cone = new THREE.Mesh(new THREE.CylinderGeometry(1, 0.08, 1, 32, 1, true), coneMat);
  holo.add(cone);
  holo.visible = false;

  let activeId: string | null = null;
  let holoOpacity = 0;
  const videos: Record<string, { v: HTMLVideoElement; t: THREE.VideoTexture; aspect: number }> = {};
  let holoFor: string | null = null;
  function ensureVideo(id: string) {
    if (videos[id]) return videos[id];
    const v = document.createElement('video');
    v.muted = true; v.loop = true; v.playsInline = true; v.preload = 'auto'; v.crossOrigin = 'anonymous';
    const canWebm = v.canPlayType('video/webm; codecs="vp9"') !== '';
    v.src = '/clips/' + id + (canWebm ? '.webm' : '.mp4');
    const t = new THREE.VideoTexture(v);
    t.colorSpace = THREE.SRGBColorSpace;
    t.minFilter = THREE.LinearFilter;
    const rec = { v, t, aspect: 0.5 };
    v.addEventListener('loadedmetadata', () => { rec.aspect = v.videoWidth / v.videoHeight; });
    videos[id] = rec;
    return rec;
  }
  function setActive(id: string | null) {
    activeId = id;
    if (id) {
      const rec = ensureVideo(id);
      rec.v.play().catch(() => {});
    }
  }

  // ---------- passing rocket (hero) ----------
  const rocketProto: { obj: THREE.Group | null } = { obj: null };
  const heroRocket = new THREE.Group();
  scene.add(heroRocket);
  heroRocket.visible = false;

  // ---------- experience: moons + rocket ----------
  const exp = new THREE.Group();
  scene.add(exp);
  exp.visible = false;
  const moonObjs: Record<string, THREE.Object3D> = {};
  let expRocket: THREE.Object3D | null = null;
  let orbitCurve: THREE.CatmullRomCurve3 | null = null;
  let orbitLine: THREE.Line | null = null;
  const MOON_ORDER = ['scriptbox', 'ikior', 'trainee', 'engineer', 'award'];

  // ---------- skills ----------
  const skills = new THREE.Group();
  scene.add(skills);
  skills.visible = false;
  type Floater = { m: THREE.Object3D; home: THREE.Vector3; vel: THREE.Vector3; phase: number; r: number };
  const floaters: Floater[] = [];

  // ---------- contact beacon tower ----------
  const beacon = new THREE.Group();
  scene.add(beacon);
  beacon.visible = false;
  if (opts.mobile) beacon.scale.setScalar(0.72);
  let beaconLamp: THREE.MeshStandardMaterial | null = null;
  let beaconBeam: THREE.Mesh | null = null;
  let beaconLight: THREE.PointLight | null = null;
  let beaconHalo: THREE.Sprite | null = null;

  function glowSprite(color: string, size: number) {
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const ctx = c.getContext('2d')!;
    const g = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, color); g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, 128, 128);
    const t = new THREE.CanvasTexture(c);
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
    s.scale.setScalar(size);
    return s;
  }

  let extrasRequested = false;
  function loadExtras() {
    if (extrasRequested) return;
    extrasRequested = true;
    loader.load('/models/experience.glb', (gltf) => {
      if (disposed) return;
      const root = gltf.scene;
      const rocket = root.getObjectByName('rocket');
      if (rocket) {
        rocket.removeFromParent();
        // flame material
        rocket.traverse((o) => {
          const m = o as THREE.Mesh;
          if (!m.isMesh) return;
          const mat = m.material as THREE.MeshStandardMaterial;
          if (mat.name === 'flame_soft') {
            m.material = new THREE.MeshBasicMaterial({ color: '#FFB35A', transparent: true, opacity: 0.85, blending: THREE.AdditiveBlending, depthWrite: false });
          }
        });
        expRocket = rocket;
        // orient: rocket local +Y is nose. We'll orient per frame.
        exp.add(rocket);
        const clone = rocket.clone(true);
        heroRocket.add(clone);
        heroRocket.scale.setScalar(0.55);
      }
      // orbit path through moon centres, extended (look up before re-parenting)
      const pts: THREE.Vector3[] = [];
      const centres = MOON_ORDER.map((n) => root.getObjectByName(n)).filter(Boolean) as THREE.Object3D[];
      for (const child of [...root.children]) exp.add(child);
      centres.forEach((m) => { moonObjs[m.name] = m; });
      if (centres.length >= 2) {
        const cs = centres.map((m) => m.position.clone());
        const first = cs[0].clone().add(cs[0].clone().sub(cs[1]).multiplyScalar(0.35));
        const last = cs[cs.length - 1].clone().add(cs[cs.length - 1].clone().sub(cs[cs.length - 2]).multiplyScalar(0.35));
        pts.push(first, ...cs, last);
        orbitCurve = new THREE.CatmullRomCurve3(pts, false, 'centripetal');
        const geo = new THREE.BufferGeometry().setFromPoints(orbitCurve.getPoints(160));
        orbitLine = new THREE.Line(geo, new THREE.LineDashedMaterial({ color: '#F2C879', dashSize: 0.18, gapSize: 0.14, transparent: true, opacity: 0.55 }));
        orbitLine.computeLineDistances();
        exp.add(orbitLine);
      }
    });
    buildSkills();
    buildBeacon();
  }

  function buildSkills() {
    const palette = ['#F2C06A', '#7FB4FF', '#B79CFF', '#FF9E7A', '#7FE0C8', '#F4E7C8'];
    const geos: THREE.BufferGeometry[] = [
      new THREE.IcosahedronGeometry(0.55, 0),
      new THREE.TorusKnotGeometry(0.36, 0.13, 96, 16),
      new THREE.BoxGeometry(0.8, 0.8, 0.8, 1, 1, 1),
      new THREE.OctahedronGeometry(0.6, 0),
      new THREE.TorusGeometry(0.45, 0.16, 20, 48),
      new THREE.DodecahedronGeometry(0.55, 0),
      new THREE.CapsuleGeometry(0.3, 0.5, 6, 16),
      new THREE.ConeGeometry(0.5, 0.9, 5),
      new THREE.SphereGeometry(0.5, 32, 24),
    ];
    const count = opts.mobile ? 7 : 9;
    for (let i = 0; i < count; i++) {
      const col = new THREE.Color(palette[i % palette.length]);
      const metal = i % 3 === 0;
      const mat = new THREE.MeshStandardMaterial({ color: col, roughness: metal ? 0.25 : 0.45, metalness: metal ? 0.85 : 0.15, flatShading: i % 2 === 0 });
      const m = new THREE.Mesh(geos[i % geos.length], mat);
      const ang = (i / count) * Math.PI * 2;
      const rad = opts.mobile ? 2.2 : 4.2;
      const home = new THREE.Vector3(Math.cos(ang) * rad + (opts.mobile ? 0 : 1.8), Math.sin(ang) * rad * 0.55 + (opts.mobile ? -1.2 : 0), Math.sin(ang * 2) * 1.2);
      m.position.copy(home);
      m.rotation.set(Math.random() * 3, Math.random() * 3, 0);
      skills.add(m);
      floaters.push({ m, home, vel: new THREE.Vector3(), phase: Math.random() * 6.28, r: 0.7 });
    }
  }

  function buildBeacon() {
    const stone = new THREE.MeshStandardMaterial({ color: '#D9D2C3', roughness: 0.7 });
    const stone2 = new THREE.MeshStandardMaterial({ color: '#B9B2C8', roughness: 0.75 });
    const red = new THREE.MeshStandardMaterial({ color: '#C8503C', roughness: 0.55 });
    const gold = new THREE.MeshStandardMaterial({ color: '#E9B85C', roughness: 0.3, metalness: 0.8 });
    const dark = new THREE.MeshStandardMaterial({ color: '#1C1E36', roughness: 0.6 });
    // rocky islet
    const rock = new THREE.Mesh(new THREE.IcosahedronGeometry(2.2, 2), new THREE.MeshStandardMaterial({ color: '#3B3F66', roughness: 0.9, flatShading: true }));
    rock.scale.set(1.3, 0.55, 1.1);
    rock.position.y = -1.1;
    beacon.add(rock);
    const base = new THREE.Mesh(new THREE.CylinderGeometry(1.05, 1.25, 0.5, 24), stone2);
    base.position.y = -0.05;
    beacon.add(base);
    const stripes = 5;
    for (let i = 0; i < stripes; i++) {
      const y0 = 0.2 + i * 0.85;
      const r0 = 0.78 - i * 0.07, r1 = 0.78 - (i + 1) * 0.07;
      const seg = new THREE.Mesh(new THREE.CylinderGeometry(r1, r0, 0.85, 28), i % 2 ? red : stone);
      seg.position.y = y0 + 0.425;
      beacon.add(seg);
    }
    const top = 0.2 + stripes * 0.85;
    const gallery = new THREE.Mesh(new THREE.CylinderGeometry(0.78, 0.7, 0.14, 28), gold);
    gallery.position.y = top + 0.07;
    beacon.add(gallery);
    const rail = new THREE.Mesh(new THREE.TorusGeometry(0.74, 0.025, 8, 40), gold);
    rail.rotation.x = Math.PI / 2; rail.position.y = top + 0.38;
    beacon.add(rail);
    beaconLamp = new THREE.MeshStandardMaterial({ color: '#FFF1C2', emissive: '#FFD27A', emissiveIntensity: 0.05, roughness: 0.2 });
    const lamp = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.7, 20), beaconLamp);
    lamp.position.y = top + 0.5;
    beacon.add(lamp);
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 0.72, 6), dark);
      post.position.set(Math.cos(a) * 0.44, top + 0.5, Math.sin(a) * 0.44);
      beacon.add(post);
    }
    const roof = new THREE.Mesh(new THREE.ConeGeometry(0.62, 0.55, 20), red);
    roof.position.y = top + 1.12;
    beacon.add(roof);
    const tip = new THREE.Mesh(new THREE.SphereGeometry(0.07, 10, 8), gold);
    tip.position.y = top + 1.45;
    beacon.add(tip);
    // door
    const door = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.5, 0.1), dark);
    door.position.set(0, 0.45, 0.76);
    beacon.add(door);
    beaconLight = new THREE.PointLight('#FFD68A', 0, 14, 1.6);
    beaconLight.position.y = top + 0.5;
    beacon.add(beaconLight);
    beaconHalo = glowSprite('rgba(255,205,120,0.8)', 4);
    beaconHalo.position.y = top + 0.5;
    beacon.add(beaconHalo);
    // beams: two opposing cones rotating
    const beamMat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      uniforms: { uOpacity: { value: 0 } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'uniform float uOpacity; varying vec2 vUv; void main(){ float a = pow(1.0 - vUv.y, 1.5) * 0.35; gl_FragColor = vec4(1.0, 0.86, 0.55, a * uOpacity); }',
    });
    const beams = new THREE.Group();
    for (const s of [0, Math.PI]) {
      const b = new THREE.Mesh(new THREE.ConeGeometry(1.3, 9, 24, 1, true), beamMat);
      b.rotation.z = Math.PI / 2;
      b.position.x = 4.5 * (s === 0 ? 1 : -1);
      if (s !== 0) b.rotation.z = -Math.PI / 2;
      beams.add(b);
    }
    beams.position.y = top + 0.5;
    beacon.add(beams);
    beaconBeam = beams as unknown as THREE.Mesh;
    beacon.userData.beamMat = beamMat;
    beacon.userData.lampY = top + 0.5;
  }

  // ---------- lights driven by coins ----------
  let collected: string[] = [];
  let lit = 0; // smoothed 0..1
  function applyLights() {
    const t = lit;
    for (const r of mats) {
      if (r.glow) r.m.emissiveIntensity = 0.35 + t * (r.name === 'glass' || r.name === 'truckglass' ? 1.9 : 1.3);
    }
  }

  // ---------- interaction ----------
  const rot = new THREE.Quaternion();
  let velX = 0, velY = 0;
  let dragging = false, moved = 0, lastX = 0, lastY = 0, downT = 0;
  let idleT = 0;
  const pointers = new Map<number, { x: number; y: number }>();
  let hoverId: string | null = null;
  const lift: Record<string, number> = {};

  let view: ViewState = { key: 'hero', local: 0, next: 'hero', blend: 0 };

  const ray = new THREE.Raycaster();
  function ndc(e: PointerEvent) {
    const rect = canvas.getBoundingClientRect();
    return new THREE.Vector2(((e.clientX - rect.left) / rect.width) * 2 - 1, -((e.clientY - rect.top) / rect.height) * 2 + 1);
  }
  function hitLandmark(e: PointerEvent): string | null {
    if (!planetReady || !planet.visible) return null;
    ray.setFromCamera(ndc(e), camera);
    const targets: THREE.Object3D[] = [];
    for (const id of IDS) { if (lms[id]) targets.push(lms[id]); if (coins[id] && coins[id].visible) targets.push(coins[id]); }
    const hits = ray.intersectObjects(targets, true);
    if (!hits.length) return null;
    let o: THREE.Object3D | null = hits[0].object;
    while (o && !/^(lm_|coin_)/.test(o.name)) o = o.parent;
    return o ? o.name.replace(/^(lm_|coin_)/, '') : null;
  }

  // skills nudging
  let nudge: Floater | null = null;
  const nudgePlane = new THREE.Plane();
  const nudgePrev = new THREE.Vector3();
  function hitFloater(e: PointerEvent) {
    if (!skills.visible) return null;
    ray.setFromCamera(ndc(e), camera);
    const hits = ray.intersectObjects(floaters.map((f) => f.m), false);
    if (!hits.length) return null;
    return floaters.find((f) => f.m === hits[0].object) ?? null;
  }

  const onDown = (e: PointerEvent) => {
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pointers.size > 1) return;
    const f = hitFloater(e);
    if (f) {
      nudge = f;
      nudgePlane.setFromNormalAndCoplanarPoint(camera.getWorldDirection(new THREE.Vector3()).negate(), f.m.getWorldPosition(new THREE.Vector3()));
      ray.setFromCamera(ndc(e), camera);
      ray.ray.intersectPlane(nudgePlane, nudgePrev);
      canvas.setPointerCapture?.(e.pointerId);
      return;
    }
    dragging = true; moved = 0; lastX = e.clientX; lastY = e.clientY; downT = performance.now();
    velX = 0; velY = 0;
    canvas.setPointerCapture?.(e.pointerId);
  };
  const onMove = (e: PointerEvent) => {
    if (nudge) {
      ray.setFromCamera(ndc(e), camera);
      const p = new THREE.Vector3();
      if (ray.ray.intersectPlane(nudgePlane, p)) {
        const d = p.clone().sub(nudgePrev);
        nudge.m.position.add(d);
        nudge.vel.copy(d.multiplyScalar(0.6));
        nudgePrev.copy(p);
      }
      return;
    }
    if (!dragging) {
      if (e.pointerType === 'mouse') {
        const h = hitLandmark(e);
        if (h !== hoverId) { hoverId = h; opts.onHover?.(h); canvas.style.cursor = h ? 'pointer' : 'grab'; }
      }
      return;
    }
    const dx = e.clientX - lastX, dy = e.clientY - lastY;
    lastX = e.clientX; lastY = e.clientY;
    moved += Math.abs(dx) + Math.abs(dy);
    const k = 0.006;
    // touch: horizontal swipes spin; vertical motion is left to page scroll
    const ddy = e.pointerType === 'touch' ? 0 : dy;
    rotateBy(dx * k, ddy * k);
    velY = dx * k; velX = ddy * k;
    idleT = 0;
  };
  const onUp = (e: PointerEvent) => {
    pointers.delete(e.pointerId);
    if (nudge) { nudge = null; return; }
    if (!dragging) return;
    dragging = false;
    if (moved < 8 && performance.now() - downT < 600) {
      const id = hitLandmark(e);
      if (id) { lift[id] = 1; opts.onPick(id); }
    }
  };
  function rotateBy(ax: number, ay: number) {
    const qy = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), ax);
    const qx = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), ay);
    rot.premultiply(qy).premultiply(qx);
  }
  // the canvas sits behind the page (stage z-index -1), so listen on window and
  // ignore presses that land on interactive UI
  const interactive = 'a,button,input,textarea,select,.panel,.topbar,.footer,.case,.moon-card,.skill-list,.about-text,.contact-inner';
  const onDownW = (e: PointerEvent) => {
    const t = e.target as HTMLElement | null;
    if (t && t !== canvas && t.closest(interactive)) return;
    onDown(e);
  };
  window.addEventListener('pointerdown', onDownW);
  window.addEventListener('pointermove', onMove);
  window.addEventListener('pointerup', onUp);
  window.addEventListener('pointercancel', onUp);
  canvas.addEventListener('pointerleave', () => { if (hoverId) { hoverId = null; opts.onHover?.(null); } });

  // ---------- sizing ----------
  void 0;
  function resize() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  const ro = new ResizeObserver(resize);
  ro.observe(canvas);
  resize();

  // ---------- camera rig ----------
  type Rig = { pos: THREE.Vector3; look: THREE.Vector3; fov: number; up?: THREE.Vector3 };
  const camPos = new THREE.Vector3(0, 1.2, 31);
  const camLook = new THREE.Vector3(-3.5, -0.1, 0);
  let camFov = 25.4;

  function heroRig(): Rig {
    if (mobile()) return { pos: new THREE.Vector3(0, 0.9, 27.0), look: new THREE.Vector3(0, 7.2, 0), fov: 46 };
    return { pos: new THREE.Vector3(0, 1.2, 31.0), look: new THREE.Vector3(-3.5, -0.1, 0), fov: 25.4 };
  }

  // project rig: camera close to landmark, landmark on the left (desktop) or top (mobile)
  const projQ: Record<string, THREE.Quaternion> = {};
  function projectRig(id: string): Rig {
    const a = anchors[id];
    if (!a) return heroRig();
    const m = mobile();
    // orientation: bring the landmark normal toward the camera, tilted so we look slightly down on it
    const target = new THREE.Vector3(0, 0.92, 0.38).normalize();
    const q = new THREE.Quaternion().setFromUnitVectors(a.n, target);
    projQ[id] = q;
    const c = a.c.clone().applyQuaternion(q);
    const n = a.n.clone().applyQuaternion(q);
    const fov = m ? 42 : 30;
    // frame the whole landmark patch with space around it: never a giant crop
    const want = a.size * (m ? 2.3 : 2.35);
    const dist = want / (2 * Math.tan(THREE.MathUtils.degToRad(fov / 2)));
    const pos = new THREE.Vector3(c.x, c.y + dist * 0.12, c.z + dist);
    const look = c.clone().add(n.clone().multiplyScalar(0.3));
    const fwd = look.clone().sub(pos).normalize();
    const right = new THREE.Vector3().crossVectors(fwd, new THREE.Vector3(0, 1, 0)).normalize();
    const up = new THREE.Vector3().crossVectors(right, fwd).normalize();
    const viewH = 2 * pos.distanceTo(look) * Math.tan(THREE.MathUtils.degToRad(fov / 2));
    if (m) look.add(up.clone().multiplyScalar(-viewH * 0.06));
    else look.add(right.clone().multiplyScalar(viewH * camera.aspect * 0.2));
    return { pos, look, fov };
  }

  function expRig(local: number): Rig {
    const m = mobile();
    // fly along the moons as the section scrolls
    const t = smooth(local);
    const x = lerp(m ? -5.5 : -6.2, m ? 4.5 : 5.2, t);
    if (m) return { pos: new THREE.Vector3(x * 0.6, 1.0, 21), look: new THREE.Vector3(x * 0.6, 0.2, 0), fov: 46 };
    return { pos: new THREE.Vector3(x * 0.35, 1.0, 20), look: new THREE.Vector3(x * 0.35, -1.3, 0), fov: 42 };
  }
  function skillsRig(): Rig {
    const m = mobile();
    return { pos: new THREE.Vector3(0, 0, m ? 12 : 13), look: new THREE.Vector3(0, m ? -0.1 : 0, 0), fov: m ? 50 : 38 };
  }
  function aboutRig(): Rig {
    if (mobile()) return { pos: new THREE.Vector3(0, 0.9, 31), look: new THREE.Vector3(0, -2.4, 0), fov: 46 };
    return { pos: new THREE.Vector3(0, 1.2, 33), look: new THREE.Vector3(-4.2, -0.1, 0), fov: 25.4 };
  }
  function contactRig(): Rig {
    const m = mobile();
    if (m) return { pos: new THREE.Vector3(0.8, 2.4, 24), look: new THREE.Vector3(0, -3.4, 0), fov: 46 };
    return { pos: new THREE.Vector3(1.5, 2.2, 17.5), look: new THREE.Vector3(-2.2, 1.5, 0), fov: 34 };
  }
  function rigFor(k: string, local: number): Rig {
    if (IDS.includes(k)) return projectRig(k);
    if (k === 'experience') return expRig(local);
    if (k === 'skills') return skillsRig();
    if (k === 'about') return aboutRig();
    if (k === 'contact') return contactRig();
    return heroRig();
  }

  // ---------- frame loop ----------
  let last = performance.now();
  let visible = true;
  const onVis = () => { visible = !document.hidden; };
  document.addEventListener('visibilitychange', onVis);
  let time = 0;
  const planetQ = new THREE.Quaternion();
  let focusBlend = 0; // 0 hero-like free rotation, 1 locked to project orientation

  function labels() {
    if (!planetReady) return;
    const rect = canvas.getBoundingClientRect();
    if (opts.onLabels) {
      const out: Record<string, Label> = {};
      for (const id of IDS) {
        const a = anchors[id];
        if (!a) continue;
        const p = a.n.clone().multiplyScalar(a.c.length() + 1.05);
        const wp = planet.localToWorld(p);
        const facing = wp.clone().normalize().dot(camera.position.clone().normalize());
        wp.project(camera);
        out[id] = { x: (wp.x * 0.5 + 0.5) * rect.width, y: (-wp.y * 0.5 + 0.5) * rect.height, visible: facing > 0.3 && wp.z < 1 && planet.visible && focusBlend < 0.5 };
      }
      opts.onLabels(out);
    }
    if (opts.onAnchors) {
      const out: Record<string, Label> = {};
      const put = (name: string, wp: THREE.Vector3) => {
        const v = wp.clone().project(camera);
        out[name] = { x: (v.x * 0.5 + 0.5) * rect.width, y: (-v.y * 0.5 + 0.5) * rect.height, visible: v.z < 1 };
      };
      if (exp.visible) for (const n of MOON_ORDER) if (moonObjs[n]) put('moon_' + n, moonObjs[n].getWorldPosition(new THREE.Vector3()));
      if (holo.visible && holoFor) put('holo', holoPlane.getWorldPosition(new THREE.Vector3()));
      if (planet.visible && activeId && anchors[activeId]) put('lm', planet.localToWorld(anchors[activeId].c.clone()));
      opts.onAnchors(out);
    }
  }

  function frame(now: number) {
    if (disposed) return;
    requestAnimationFrame(frame);
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    if (!visible || !planetReady) return;
    time += dt;

    const key0 = view.key;
    const inProject = IDS.includes(key0) || (IDS.includes(view.next) && view.blend > 0.5);
    const projId = IDS.includes(key0) ? key0 : view.next;
    const wantFocus = IDS.includes(key0) ? 1 : IDS.includes(view.next) ? view.blend : 0;
    focusBlend += (wantFocus - focusBlend) * Math.min(1, dt * 3);

    // free rotation (hero etc.)
    if (!dragging) {
      if (Math.abs(velX) > 0.00005 || Math.abs(velY) > 0.00005) {
        rotateBy(velY, velX);
        const damp = Math.pow(0.94, dt * 60);
        velX *= damp; velY *= damp;
      } else if (!opts.reduced) {
        idleT += dt;
        if (idleT > 1.2) rotateBy(dt * 0.07, 0);
      }
    }

    // planet orientation
    if (anchors[projId] && focusBlend > 0.001) {
      const rigQ = projQ[projId] ?? (projectRig(projId), projQ[projId]);
      const slow = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0.42, 1).normalize(), opts.reduced ? 0 : Math.sin(time * 0.25) * 0.35 + (dragging ? 0 : 0));
      const target = slow.multiply(rigQ);
      planetQ.slerp(target, Math.min(1, dt * 2.2));
      // blend between free and focus
      planet.quaternion.copy(rot).slerp(planetQ, smooth(focusBlend));
    } else {
      planet.quaternion.copy(rot);
      planetQ.copy(rot);
    }
    void inProject;

    // camera
    const rA = rigFor(key0, view.local);
    const rB = rigFor(view.next, view.next === key0 ? view.local : 0);
    const b = smooth(view.blend);
    const tp = rA.pos.clone().lerp(rB.pos, b);
    const tl = rA.look.clone().lerp(rB.look, b);
    const tf = lerp(rA.fov, rB.fov, b);
    const k = opts.reduced ? 1 : Math.min(1, dt * 4.5);
    camPos.lerp(tp, k);
    camLook.lerp(tl, k);
    camFov = lerp(camFov, tf, k);
    camera.position.copy(camPos);
    camera.lookAt(camLook);
    if (Math.abs(camera.fov - camFov) > 0.01) { camera.fov = camFov; camera.updateProjectionMatrix(); }

    // visibility of groups
    const showExp = key0 === 'experience' || view.next === 'experience';
    const showSkills = key0 === 'skills' || view.next === 'skills';
    const showBeacon = key0 === 'contact' || view.next === 'contact';
    const planetShown = !(key0 === 'experience' || key0 === 'skills' || key0 === 'contact');
    if ((showExp || showSkills || showBeacon) ) loadExtras();
    exp.visible = showExp;
    skills.visible = showSkills;
    beacon.visible = showBeacon;
    planet.visible = planetShown;
    // fade planet by scaling? keep simple: hide when fully in other scene
    if (key0 === 'experience' && view.blend < 0.5 && view.next === 'experience') planet.visible = true;
    if ((key0 === 'skills' && view.next !== 'skills') || (key0 === 'contact' && view.next !== 'contact')) planet.visible = false;
    if (key0 === 'experience' && (view.next === 'experience' || view.blend > 0.6)) planet.visible = false;

    // place groups in front of camera rigs: groups live at origin; camera rigs look at origin. OK.

    // clouds drift
    if (clouds && !opts.reduced) clouds.rotation.y += dt * 0.05;

    // coins bob + sparkle
    const s = opts.reduced ? 1 : 1 + Math.sin(time * 2.4) * 0.06;
    for (const id of IDS) {
      if (coins[id]) {
        coins[id].visible = !collected.includes(id);
        coins[id].scale.setScalar(s);
        if (!opts.reduced) coins[id].rotateY(dt * 0.8);
      }
    }
    if (sparkles) {
      const arr = sparkles.geometry.getAttribute('position') as THREE.BufferAttribute;
      sparkleData.forEach((sd, i) => {
        const c = coins[sd.id];
        if (!c || !c.visible) { arr.setXYZ(i, 0, 0, 0); return; }
        const p = new THREE.Vector3().setFromMatrixPosition(c.matrixWorld);
        planet.worldToLocal(p);
        arr.setXYZ(i, p.x + sd.off.x, p.y + sd.off.y + Math.sin(time * 2 + i) * 0.05, p.z + sd.off.z);
      });
      arr.needsUpdate = true;
      (sparkles.material as THREE.ShaderMaterial).uniforms.uTime.value = time;
      sparkles.visible = focusBlend < 0.6;
    }

    // walkers
    for (const w of walkers) {
      const t = w.phase + time * w.speed * 4;
      const base = w.g.userData.base as THREE.Vector3;
      const p = base.clone().applyAxisAngle(w.axis, Math.sin(t) * 0.35).multiplyScalar(w.r);
      w.g.position.copy(p);
      const up = p.clone().normalize();
      const tangent = new THREE.Vector3().crossVectors(w.axis, up).normalize().multiplyScalar(Math.cos(t) >= 0 ? 1 : -1);
      const m = new THREE.Matrix4().lookAt(new THREE.Vector3(), tangent.clone().negate(), up);
      w.g.quaternion.setFromRotationMatrix(m);
      if (!opts.reduced) w.legs.forEach((l, i) => { l.rotation.x = Math.sin(time * 9 + i * Math.PI) * 0.6; });
    }

    // landmark lift on hover / active
    for (const id of IDS) {
      const lm = lms[id];
      const a = anchors[id];
      if (!lm || !a) continue;
      const want = (hoverId === id ? 1 : 0) || (lift[id] ?? 0) > 0.05 ? 1 : 0;
      lift[id] = lerp(lift[id] ?? 0, Math.max(want, (lift[id] ?? 0) * 0.9), Math.min(1, dt * 6));
      if ((lift[id] ?? 0) < 0.02 && hoverId !== id) lift[id] = 0;
      const amt = lift[id] * 0.12 + (activeId === id && focusBlend > 0.5 ? 0.04 : 0);
      lm.position.copy(lm.userData.base).add(a.n.clone().multiplyScalar(amt));
      if (coins[id]) coins[id].position.copy(a.n.clone().multiplyScalar(amt));
    }

    // lights from coins
    const target = collected.length / IDS.length;
    lit += (target - lit) * Math.min(1, dt * 2);
    applyLights();

    // hologram
    const wantHolo = activeId && anchors[activeId] && focusBlend > 0.55 ? 1 : 0;
    holoOpacity += ((wantHolo ? 1 : 0) - holoOpacity) * Math.min(1, dt * 3);
    if (activeId && anchors[activeId]) {
      if (holoFor !== activeId) {
        holoFor = activeId;
        const rec = ensureVideo(activeId);
        holoMat.uniforms.uMap.value = rec.t;
      }
      const a = anchors[activeId];
      const rec = videos[activeId];
      const aspect = rec?.aspect || 0.5;
      const hgt = 2.7;
      const wide = aspect > 1;
      const hh = wide ? 1.05 : hgt;
      holoPlane.scale.set(hh * aspect, hh, 1);
      holoMat.uniforms.uAspect.value = aspect;
      const bottom = a.c.clone().add(a.n.clone().multiplyScalar(1.25));
      const centre = bottom.clone().add(a.n.clone().multiplyScalar(hh / 2 + 0.25));
      holoPlane.position.copy(centre);
      // face outward and toward camera: orient plane so its normal is perpendicular to n and faces camera
      const camLocal = planet.worldToLocal(camera.position.clone()).normalize();
      const look = camLocal.clone().sub(a.n.clone().multiplyScalar(camLocal.dot(a.n))).normalize();
      const yAx = a.n.clone();
      const zAx = look.clone().addScaledVector(yAx, -look.dot(yAx)).normalize();
      const xAx = new THREE.Vector3().crossVectors(yAx, zAx).normalize();
      const mtx = new THREE.Matrix4().makeBasis(xAx, yAx, zAx);
      holoPlane.quaternion.setFromRotationMatrix(mtx);
      const coneH = 0.95;
      cone.scale.set(hh * aspect * 0.5, coneH, hh * aspect * 0.5);
      cone.position.copy(bottom.clone().add(a.n.clone().multiplyScalar(-coneH / 2 + 0.05)));
      cone.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), a.n);
      holoMat.uniforms.uTime.value = time;
      holoMat.uniforms.uOpacity.value = holoOpacity;
      coneMat.uniforms.uOpacity.value = holoOpacity * 0.9;
    }
    holo.visible = holoOpacity > 0.01 && planet.visible;

    // hero rocket passes by
    if (rocketProto.obj === null && heroRocket.children.length) rocketProto.obj = heroRocket;
    if (heroRocket.children.length) {
      const period = 16;
      const tt = (time % period) / period;
      const show = planet.visible && focusBlend < 0.3 && !opts.reduced;
      heroRocket.visible = show && tt < 0.75;
      const u = tt / 0.75;
      const x = lerp(14, -16, u);
      const y = 3.2 + Math.sin(u * Math.PI) * 1.2 + (mobile() ? 4.5 : 0);
      heroRocket.position.set(x, y, 4);
      // nose points along -X: rocket local +Y is nose
      heroRocket.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(-1, -0.08, 0).normalize());
    }

    // experience animation
    if (exp.visible) {
      for (const n of MOON_ORDER) if (moonObjs[n] && !opts.reduced) moonObjs[n].rotation.y += dt * 0.12;
      if (expRocket && orbitCurve) {
        const t = clamp(view.key === 'experience' ? view.local : view.next === 'experience' ? 0 : 1);
        const u = lerp(0.04, 0.96, t);
        const p = orbitCurve.getPointAt(u);
        const tan = orbitCurve.getTangentAt(u).normalize();
        expRocket.position.copy(p).add(new THREE.Vector3(0, -0.2, 1.6));
        const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), tan);
        expRocket.quaternion.copy(q);
      }
      if (!opts.reduced) exp.rotation.y = Math.sin(time * 0.1) * 0.04;
    }

    // skills floaters
    if (skills.visible) {
      for (const f of floaters) {
        if (f !== nudge) {
          const toHome = f.home.clone().sub(f.m.position).multiplyScalar(0.8);
          f.vel.add(toHome.multiplyScalar(dt));
          f.vel.multiplyScalar(Math.pow(0.25, dt));
          f.m.position.add(f.vel.clone().multiplyScalar(dt * 3));
        }
        if (!opts.reduced) {
          f.m.rotation.x += dt * 0.25;
          f.m.rotation.y += dt * 0.35;
          f.m.position.y += Math.sin(time * 0.9 + f.phase) * dt * 0.12;
        }
      }
    }

    // beacon
    if (beacon.visible) {
      const on = view.key === 'contact' ? smooth((view.local - 0.05) / 0.5) : 0.2;
      const pulse = 0.85 + 0.15 * Math.sin(time * 2.2);
      if (beaconLamp) beaconLamp.emissiveIntensity = 0.05 + on * 3.2 * pulse;
      if (beaconLight) beaconLight.intensity = on * 30;
      if (beaconHalo) { beaconHalo.material.opacity = on * 0.9; beaconHalo.scale.setScalar(2 + on * 3.5 * pulse); }
      const bm = beacon.userData.beamMat as THREE.ShaderMaterial | undefined;
      if (bm) bm.uniforms.uOpacity.value = on;
      if (beaconBeam && !opts.reduced) beaconBeam.rotation.y += dt * 0.6;
      if (!opts.reduced) beacon.rotation.y = Math.sin(time * 0.15) * 0.25 - 0.3;
    }

    // glitch on prompt injection
    if (!opts.reduced) {
      const g = Math.sin(now / 90) * Math.sin(now / 37);
      for (const r of mats) if (r.name === 'pi_a' || r.name === 'pi_b') r.m.emissiveIntensity = 1.2 + Math.max(0, g) * 1.8;
    }

    labels();
    (window as unknown as { __dbg?: unknown }).__dbg = { holoOpacity, activeId, focusBlend, holoVisible: holo.visible, planePos: holoPlane.position.toArray(), scale: holoPlane.scale.toArray(), map: !!holoMat.uniforms.uMap.value, pq2: holoPlane.quaternion.toArray(), n: anchors[activeId ?? '']?.n.toArray(), parentQ: planet.quaternion.toArray(), key0, next: view.next, blend: view.blend, pq: planet.quaternion.toArray(), cam: camera.position.toArray() };
    renderer.render(scene, camera);
  }
  requestAnimationFrame(frame);

  return {
    setView(v) { view = v; },
    setCollected(ids) { collected = ids.slice(); },
    setActive,
    spin() { velY = opts.reduced ? 0.035 : 0.09; velX = 0; idleT = 0; },
    destroy() {
      disposed = true;
      ro.disconnect();
      document.removeEventListener('visibilitychange', onVis);
      window.removeEventListener('pointerdown', onDownW);
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', onUp);
      for (const id in videos) { videos[id].v.pause(); videos[id].v.removeAttribute('src'); videos[id].t.dispose(); }
      renderer.dispose();
      draco.dispose();
    },
  };
}
