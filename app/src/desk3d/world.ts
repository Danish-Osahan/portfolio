// The live desk: the Blender scene (public/models/desk.glb) with cannon-es physics.
// Drawers slide on kinematic bodies, loose things are dynamic boxes you can grab and throw.
// Frames are drawn only while something moves, so an idle page costs nothing.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js';
import * as CANNON from 'cannon-es';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import * as sfx from '../desk/sound';
import { paintAbout } from './laptop';
import { Terminal } from './terminal';
import { Lanyard } from './lanyard';
import { createAmbient, type Ambient } from './ambient';

export type View = 'desk' | 'about' | 'monitor' | 'top' | 'badges' | 'contact';
export const VIEWS: View[] = ['desk', 'about', 'top', 'badges', 'contact'];
export type Pick = { kind: 'project' | 'role' | 'mail'; id: string };
export type WorldOpts = {
  canvas: HTMLCanvasElement;
  mobile: boolean;
  onPick: (p: Pick) => void;
  onFocus: (p: Pick | null) => void;
  onHover: (h: { label: string; x: number; y: number } | null) => void;
  onView: (v: View) => void;
  onProgress: (f: number) => void;
  onReady: () => void;
  onError: (e: unknown) => void;
};
export type Draft = { name: string; text: string; sent: boolean } | null;
export type DeskWorld = { draft: (d: Draft) => void; setView: (v: View) => void; focusStep: (dir: number) => void; unfocus: () => void; run: (cmd: string) => void; dispose: () => void };

type V3 = [number, number, number];
// glTF is Y-up: Blender (x, y, z) is (x, z, -y) here, with the desk top at y = 0
const CAM: Record<View, { pos: V3; look: V3 }> = {
  desk: { pos: [0, 0.56, 1.12], look: [-0.04, 0.14, -0.08] },
  about: { pos: [0, 0, 0], look: [-0.44, 0.1, -0.2] }, // looks come from the screens once loaded
  monitor: { pos: [0, 0, 0], look: [0.05, 0.29, -0.32] },
  top: { pos: [-0.62, 0.66, 1.0], look: [-0.6, -0.15, 0.4] },
  badges: { pos: [-0.62, 0.5, 0.98], look: [-0.6, -0.3, 0.42] },
  contact: { pos: [0.30, 0.34, 0.62], look: [0.24, 0.0, 0.24] },
};
const NOTE_Y = 0.8, NOTE_Z = -0.586; // the menu's sticky notes: top edge height, and just off the wall
const OPEN = 0.36; // how far a drawer comes out, metres
// The screen part of each recording, as fractions [x0, y0, x1, y1]: no black bars, no device rim, and no status bar,
// since the phone draws its own (a recorded notch on top of the phone's punch-hole read as fake)
const CLIPS: Record<string, [number, number, number, number]> = {
  profinwealth: [0, 0.055, 1, 0.945], wysely: [0.07, 0.092, 0.93, 0.955], medsaver: [0, 0, 1, 1], snackjam: [0, 0.04, 1, 1],
  threads: [0.06, 0.07, 0.94, 0.95], promptinjection: [0, 0, 1, 1], ycdir: [0, 0, 1, 1],
};
const LANDSCAPE = new Set(['promptinjection', 'ycdir']); // the phone turns sideways for these
const PROJECT_ORDER = ['profinwealth', 'wysely', 'medsaver', 'snackjam', 'promptinjection', 'threads', 'ycdir'];
const ROLE_ORDER = ['scriptbox', 'ikior', 'trainee', 'engineer'];
const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);

type Dyn = { node: THREE.Object3D; body: CANNON.Body; snd: string; pid?: string; last: number };
type Drawer = { node: THREE.Object3D; body: CANNON.Body; z0: number; target: number; moving: boolean; id: string };

export function createWorld(o: WorldOpts): DeskWorld {
  const { canvas, mobile } = o;
  // low power: a phone with few cores or little memory, or anyone asking to save data. Fewer pixels, no MSAA,
  // no shadow map (the contact blobs stay), plain window glass. A fast phone that still drops frames joins it at runtime.
  const nav = navigator as Navigator & { deviceMemory?: number; connection?: { saveData?: boolean } };
  let low = (mobile && ((nav.hardwareConcurrency ?? 8) <= 4 || (nav.deviceMemory ?? 8) <= 4)) || !!nav.connection?.saveData || /[?&]low\b/.test(location.search);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: !low, powerPreference: 'high-performance' });
  renderer.setPixelRatio(low ? 1 : Math.min(devicePixelRatio, mobile ? 1.5 : 1.75));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 0.95;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false; // only redrawn when something moves; the ambient frames don't need it

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0b0c0c);
  const pmrem = new THREE.PMREMGenerator(renderer);
  let envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environment = envTex;
  scene.environmentIntensity = 0.07;
  // Realism pass: the reflections on the live props (phones, badges, metal, glass) come from a small photographic
  // indoor HDRI instead of the synthetic room, so highlights and reflections have the shape and warmth of a real room.
  // 256x128 Radiance, ~130 KB, fetched after the desk is up. Low-power devices keep the synthetic room.
  let envIsHdri = false;
  const ENV_GAIN = 0.55; // the HDRI is brighter than the synthetic room; this keeps the props at the same overall brightness
  function loadHdri() {
    if (low) return;
    new HDRLoader().load('/hdri/lounge-256.hdr', (hdr) => {
      if (disposed) { hdr.dispose(); return; }
      hdr.mapping = THREE.EquirectangularReflectionMapping;
      const t = pmrem.fromEquirectangular(hdr).texture;
      hdr.dispose();
      const old = envTex;
      envTex = t; envIsHdri = true;
      scene.environment = t;
      old.dispose();
      kick(0.3);
    }, undefined, () => { /* keep the synthetic room */ });
  }

  const camera = new THREE.PerspectiveCamera(36, 1, 0.02, 20);
  const camPos = new THREE.Vector3(...CAM.desk.pos), camLook = new THREE.Vector3(...CAM.desk.look);
  const wantPos = camPos.clone(), wantLook = camLook.clone();
  let view: View = 'desk';

  // lights: the desk lamp is the only one casting shadows
  const hemi = new THREE.HemisphereLight(0x9fb0c0, 0x0a0a0a, 0.12); scene.add(hemi);
  const lamp = new THREE.SpotLight(0xffcf98, 45, 0, 0.7, 0.85, 2);
  lamp.castShadow = !low;
  lamp.shadow.mapSize.set(mobile ? 512 : 1024, mobile ? 512 : 1024);
  lamp.shadow.camera.near = 0.05; lamp.shadow.camera.far = 3;
  lamp.shadow.bias = -0.0004; lamp.shadow.normalBias = 0.015; lamp.shadow.radius = 4;
  scene.add(lamp, lamp.target);
  const heater = new THREE.PointLight(0xff6b24, 1.6, 0, 2); heater.position.set(-1.0, -0.25, 0.4); scene.add(heater);
  const glow = new THREE.PointLight(0xdfe6ff, 0.5, 0, 2); glow.position.set(0.05, 0.3, -0.12); scene.add(glow);
  const drawerFill = new THREE.SpotLight(0xffe2c0, 5, 0, 0.55, 0.8, 2);
  drawerFill.position.set(-0.45, 0.55, 1.35); drawerFill.target.position.set(-0.45, -0.22, 0.45); scene.add(drawerFill, drawerFill.target);
  const baked: THREE.Mesh[] = [], bakeMats: THREE.MeshBasicMaterial[] = [];
  let laptop: THREE.Mesh | null = null, monitor: THREE.Mesh | null = null;
  const lanyards: Lanyard[] = [];
  let glassMesh: THREE.Mesh | null = null;
  // moonlight from the window for the things that move; the fixed parts have it baked in
  const dayCol = new THREE.Color(0xfff0dc);
  const moon = new THREE.PointLight(0x9fb8ff, 1.1, 0, 2); moon.position.set(-0.72, 0.55, -0.42); scene.add(moon);
  // contact shadows: a soft dark patch under everything loose, so nothing looks pasted onto the drawer floor
  const blobs: { d: Dyn; mesh: THREE.Mesh; hx: number; hz: number; base: number; key: string }[] = [];
  let blobTex: THREE.CanvasTexture | null = null;
  let ambient: Ambient | null = null, ambTimer = 0, shadowDirty = true;
  const wakers: { mat: THREE.MeshStandardMaterial; base: number; off: number }[] = [];
  // the opening shot: a dark room, the lamp clicks on, the camera slides from the lamp past the figures and settles on the desk
  let intro: null | { t: number; pos: THREE.CatmullRomCurve3; look: THREE.CatmullRomCurve3; clicked: boolean } = null;
  const INTRO_HOLD = 0.7, INTRO_MOVE = 4.3;
  // the lamp catching: [seconds, level], a stutter then steady; the sound is scheduled from the same list
  const FLICK: [number, number][] = [[0, 0.9], [0.05, 0.08], [0.11, 0.55], [0.16, 0], [0.33, 1], [0.38, 0.25], [0.45, 1]];
  let flickAt = -99;
  function lampSwitch(on = !lampOn) {
    lampOn = on;
    if (on) { flickAt = performance.now() / 1000; sfx.flicker(FLICK); } else sfx.lampClick();
    kick(1);
  }
  let lampOn = false, lampLevel = 0, bulb: THREE.MeshStandardMaterial | null = null;

  // physics
  const world = new CANNON.World({ gravity: new CANNON.Vec3(0, -9.82, 0), allowSleep: true });
  world.broadphase = new CANNON.SAPBroadphase(world);
  (world.solver as CANNON.GSSolver).iterations = 12;
  world.defaultContactMaterial.friction = 0.45;
  world.defaultContactMaterial.restitution = 0.12;
  const dyns: Dyn[] = [], drawers: Drawer[] = [];
  const badges: { node: THREE.Object3D; id: string }[] = [];
  const lampNodes: THREE.Object3D[] = [];

  const v3 = new THREE.Vector3(), q = new THREE.Quaternion(), s3 = new THREE.Vector3();
  const toVec = (v: THREE.Vector3) => new CANNON.Vec3(v.x, v.y, v.z);
  const toQuat = (x: THREE.Quaternion) => new CANNON.Quaternion(x.x, x.y, x.z, x.w);
  const kindOf = (n: THREE.Object3D | null) => { while (n) { if (n.userData.kind && n.userData.kind !== 'static') return n; n = n.parent; } return null; };

  const draco = new DRACOLoader().setDecoderPath('/draco/');
  const loader = new GLTFLoader().setDRACOLoader(draco);
  let disposed = false;
  loader.load('/models/desk.glb', (g) => { if (!disposed) build(g.scene); }, (e) => o.onProgress(e.total ? e.loaded / e.total : Math.min(0.95, e.loaded / 1.9e6)), o.onError);

  function build(root: THREE.Object3D) {
    scene.add(root);
    root.updateMatrixWorld(true);
    root.traverse((m) => {
      const mesh = m as THREE.Mesh;
      if (!mesh.isMesh) return;
      mesh.castShadow = true; mesh.receiveShadow = true;
      const mat = mesh.material as THREE.MeshPhysicalMaterial;
      // real transmission costs a whole extra pass; a thin clear plastic reads the same here
      if (mat.transmission > 0) {
        // badge sleeves and the figure bases: a clear coat that catches the room, without a transmission pass
        mesh.material = new THREE.MeshPhysicalMaterial({ color: 0xffffff, transparent: true, opacity: 0.16, roughness: 0.04, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.03, envMapIntensity: 3, depthWrite: false });
        mesh.castShadow = false;
      }
      // screens, glass and printed faces sit a hair above their bodies; at desk distance the depth buffer can't tell them apart
      // and they shimmer as the camera sways, which reads as the lights flickering. Pull them forward instead.
      if (/_scr$|^card_|^cardb_|^laptop|^monitor/.test(mat.name ?? '')) { mat.polygonOffset = true; mat.polygonOffsetFactor = -2; mat.polygonOffsetUnits = -8; }
      // phones: glass and polished metal only look real when they reflect the room, so they get their own glossy materials
      const ph = /^(profin|wysely|medsaver|snackjam|threads|ycdir|lit|tablet|testphone)_(m|rail|blk|bm)$/.exec(mat.name ?? '');
      if (ph) {
        const metal = ph[2] === 'rail';
        mesh.material = new THREE.MeshPhysicalMaterial({
          name: mat.name, color: mat.color, metalness: metal ? 1 : 0, roughness: metal ? 0.28 : ph[2] === 'blk' ? 0.06 : 0.22,
          clearcoat: metal ? 0 : 1, clearcoatRoughness: 0.04, envMapIntensity: metal ? 9 : 6, specularIntensity: 1,
        });
        mesh.material.userData.keep = true;
        return;
      }
      if (mat.name === 'bulb') bulb = mat;
      else if (mat.emissiveIntensity && mat.emissive && mat.emissive.getHex() !== 0) mat.emissiveIntensity *= 0.7; // screens sit under the lamp, not over it
      if (mat.name?.startsWith('bake_')) { baked.push(mesh); return; }
      if (mat.name === 'window_scr') glassMesh = mesh;
      if (mat.name === 'laptop_scr') laptop = mesh;
      else if (mat.name === 'monitor_scr') monitor = mesh;
    });

    applyBakes();
    mergeFlat(root);
    // tiny parts cast shadows nobody sees, and each caster is another draw call in the shadow pass
    root.traverse((m) => {
      const mesh = m as THREE.Mesh;
      if (!mesh.isMesh) return;
      mesh.geometry.computeBoundingSphere();
      if (mesh.geometry.boundingSphere!.radius < 0.02) mesh.castShadow = false;
    });
    const nodes: THREE.Object3D[] = [];
    root.traverse((n) => nodes.push(n));
    // the bulb is where the lamp light comes from
    const bulbMesh = nodes.find((n) => (n as THREE.Mesh).isMesh && ((n as THREE.Mesh).material as THREE.Material).name === 'bulb');
    if (bulbMesh) { new THREE.Box3().setFromObject(bulbMesh).getCenter(lamp.position); }
    else lamp.position.set(0.58, 0.39, -0.3);
    lamp.target.position.set(0.0, 0, 0.06);

    // static colliders: one body, a box per surface
    const ground = new CANNON.Body({ mass: 0, type: CANNON.Body.STATIC });
    for (const n of nodes.filter((n) => n.userData.col)) {
      const he = new CANNON.Vec3(n.userData.hx, n.userData.hz, n.userData.hy);
      const dn = drawerOf(n);
      n.getWorldPosition(v3); n.getWorldQuaternion(q);
      if (dn) continue; // added to its drawer below
      ground.addShape(new CANNON.Box(he), toVec(v3), toQuat(q));
    }
    world.addBody(ground);

    // drawers: kinematic bodies that slide toward the viewer
    for (const dn of nodes.filter((n) => n.userData.kind === 'drawer')) {
      dn.getWorldPosition(v3);
      const body = new CANNON.Body({ mass: 0, type: CANNON.Body.KINEMATIC, position: toVec(v3) });
      for (const c of nodes.filter((n) => n.userData.col && drawerOf(n) === dn)) {
        c.getWorldPosition(s3); dn.worldToLocal(s3); c.getWorldQuaternion(q);
        body.addShape(new CANNON.Box(new CANNON.Vec3(c.userData.hx, c.userData.hz, c.userData.hy)), toVec(s3), toQuat(q));
      }
      world.addBody(body);
      drawers.push({ node: dn, body, z0: v3.z, target: 0, moving: false, id: dn.userData.pid });
    }

    // loose things: a box each, sized from its own geometry
    for (const n of nodes.filter((n) => n.userData.kind === 'dyn')) {
      n.updateWorldMatrix(true, true);
      const inv = n.matrixWorld.clone().invert(), box = new THREE.Box3(), mm = new THREE.Matrix4();
      n.traverse((m) => {
        const mesh = m as THREE.Mesh;
        if (!mesh.isMesh) return;
        mesh.geometry.computeBoundingBox();
        box.union(mesh.geometry.boundingBox!.clone().applyMatrix4(mm.multiplyMatrices(inv, mesh.matrixWorld)));
      });
      const size = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
      scene.attach(n);
      n.getWorldPosition(v3); n.getWorldQuaternion(q);
      const body = new CANNON.Body({ mass: n.userData.mass || 0.2, position: toVec(v3), quaternion: toQuat(q), linearDamping: 0.05, angularDamping: 0.3 });
      body.addShape(new CANNON.Box(new CANNON.Vec3(Math.max(size.x / 2, 0.004), Math.max(size.y / 2, 0.004), Math.max(size.z / 2, 0.004))), toVec(c));
      body.sleepSpeedLimit = 0.12; body.sleepTimeLimit = 0.5; // thin stacked boxes jitter just above a tighter limit and keep the loop awake
      world.addBody(body); body.sleep();
      const d: Dyn = { node: n, body, snd: n.userData.snd || 'plastic', pid: n.userData.pid, last: 0 };
      body.addEventListener('collide', (e: { contact: CANNON.ContactEquation }) => {
        const now = performance.now();
        if (now - d.last < 70) return;
        d.last = now;
        sfx.impact(d.snd, Math.abs(e.contact.getImpactVelocityAlongNormal()));
      });
      dyns.push(d);
    }

    for (const n of nodes.filter((n) => n.userData.kind === 'badge')) badges.push({ node: n, id: n.userData.pid });
    nodes.filter((n) => n.userData.kind === 'lamp').forEach((n) => lampNodes.push(n));
    chair = nodes.find((n) => n.userData.kind === 'chair') ?? null;

    resize();
    setupScreens();
    // lanyards: live ropes from each badge's clip
    for (const b of badges) {
      const path = b.node.userData.strap as number[] | undefined;
      let sp: THREE.Object3D | null = b.node.parent;
      while (sp && sp.userData.kind !== 'drawer') sp = sp.parent;
      if (!path || !sp) continue;
      const space = sp;
      new THREE.TextureLoader().load('/desk/strap_' + (b.node.userData.strap_i ?? 0) + '.webp', (t) => { lanyards.push(new Lanyard(b.node, space, path, t)); kick(0.3); });
    }
    const chai = dyns.find((d) => d.node.name === 'chai')?.node;
    ambient = createAmbient(scene, lamp, chai, mobile || low, low ? undefined : glassMesh ?? undefined);
    setSky(phaseNow());
    makeBlobs();
    makeNotes();
    makeLights();
    // screens that wake up now and then, like a phone getting a message
    for (const id of ['mail', 'testphone']) dyns.filter((d) => d.pid === id).forEach((d) => d.node.traverse((m) => {
      const mt = (m as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined;
      if (mt?.emissiveMap) wakers.push({ mat: mt, base: mt.emissiveIntensity, off: wakers.length * 9 });
    }));
    resize();
    // compile every shader and upload every texture now, behind the loading screen, so the opening shot doesn't stutter
    // while the GPU does it frame by frame
    const maps = new Set<THREE.Texture>();
    scene.traverse((m) => {
      const ms = (m as THREE.Mesh).material; if (!ms) return;
      for (const mt of Array.isArray(ms) ? ms : [ms]) for (const v of Object.values(mt)) if ((v as THREE.Texture)?.isTexture) maps.add(v as THREE.Texture);
    });
    maps.forEach((t) => renderer.initTexture(t));
    void renderer.compileAsync(scene, camera).catch(() => {}).then(() => {
      if (disposed) return;
      startIntro(); camera.position.copy(camPos); camera.lookAt(camLook);
      renderer.shadowMap.needsUpdate = true; renderer.render(scene, camera); // the shadow pass compiles on its first draw
      o.onReady();
      loadHdri();
    });
  }

  // Draw calls: every container's plain-coloured meshes become one mesh per (roughness, metalness),
  // with the colour moved into the vertices. Textured, see-through and animated materials stay as they are.
  function mergeFlat(root: THREE.Object3D) {
    const containers = new Set<THREE.Object3D>();
    root.traverse((m) => { if ((m as THREE.Mesh).isMesh && m.parent) containers.add(m.parent); });
    const col = new THREE.Color();
    for (const c of containers) {
      const groups = new Map<string, { mat: THREE.Material; geos: THREE.BufferGeometry[]; meshes: THREE.Mesh[] }>();
      for (const m of [...c.children]) {
        const mesh = m as THREE.Mesh, mat = mesh.material as THREE.MeshStandardMaterial;
        if (!mesh.isMesh || Array.isArray(mat) || mat.map || mat.userData.keep || mat.transparent || mat.name === 'bulb' || mat.name.endsWith('_scr') || !mat.isMeshStandardMaterial) continue;
        const glow = mat.emissive.getHex() !== 0 && mat.emissiveIntensity > 0;
        const key = glow ? 'glow' : mat.roughness.toFixed(1) + '|' + (mat.metalness > 0.5 ? 1 : 0);
        if (glow) col.copy(mat.emissive).multiplyScalar(mat.emissiveIntensity); else col.copy(mat.color);
        const src = mesh.geometry, g = new THREE.BufferGeometry();
        g.setAttribute('position', src.getAttribute('position'));
        g.setAttribute('normal', src.getAttribute('normal'));
        const n = src.getAttribute('position').count, cols = new Float32Array(n * 3);
        for (let i = 0; i < n; i++) cols.set([col.r, col.g, col.b], i * 3);
        g.setAttribute('color', new THREE.BufferAttribute(cols, 3));
        g.setIndex(src.index ?? [...Array(n).keys()]);
        mesh.updateMatrix(); g.applyMatrix4(mesh.matrix);
        let e = groups.get(key);
        if (!e) {
          const shared = glow ? new THREE.MeshBasicMaterial({ vertexColors: true })
            : new THREE.MeshStandardMaterial({ vertexColors: true, roughness: mat.roughness, metalness: mat.metalness > 0.5 ? 1 : 0 });
          groups.set(key, e = { mat: shared, geos: [], meshes: [] });
        }
        e.geos.push(g); e.meshes.push(mesh);
      }
      for (const e of groups.values()) {
        if (e.meshes.length < 2) continue;
        const merged = mergeGeometries(e.geos, false);
        if (!merged) continue;
        for (const m of e.meshes) { c.remove(m); m.geometry.dispose(); }
        const out = new THREE.Mesh(merged, e.mat);
        out.name = c.name + '_merged'; out.castShadow = out.receiveShadow = true;
        c.add(out);
      }
    }
  }

  // Fixed parts carry Cycles light baked into images: unlit, one draw call each, and they look like the renders.
  // A shadow-only sheet on the desk top keeps real shadows from things that move.
  function applyBakes() {
    const tl = new THREE.TextureLoader();
    for (const m of baked) {
      const name = (m.material as THREE.Material).name.replace('bake_', '');
      const file = '/models/bake/' + name + (mobile && name !== 'lamp' ? '-half' : '') + '.webp';
      const mat = new THREE.MeshBasicMaterial({ color: 0x111111 });
      tl.load(file, (t) => {
        t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 4;
        mat.map = t; mat.color.set(0xffffff); mat.needsUpdate = true; kick(0.3);
      });
      mat.toneMapped = false; // the bake already went through Blender's view transform
      m.material = mat; m.receiveShadow = false; bakeMats.push(mat);
    }
    const sheet = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 0.9).rotateX(-Math.PI / 2), new THREE.ShadowMaterial({ opacity: 0.45, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4 }));
    sheet.position.set(0, 0.0008, -0.1); // the desk top: 1.8 × 0.9 m, centred 10 cm back
    sheet.receiveShadow = true; sheet.renderOrder = 1; // these two sat inside the comment above, so the desk never caught the lamp's shadows
    scene.add(sheet);
  }

  // Screens: the laptop shows the about page, the monitor runs a terminal. Each has its own view that fits it.
  const SCREEN_SIZE: Record<string, [number, number]> = { about: [0.28, 0.18], monitor: [0.6, 0.335] };
  const screenN: Record<string, THREE.Vector3> = {};
  function setupScreen(m: THREE.Mesh, v: 'about' | 'monitor', cv: HTMLCanvasElement) {
    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace; tex.flipY = false; tex.anisotropy = 4;
    m.material = new THREE.MeshBasicMaterial({ map: tex, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 });
    m.userData.kind = 'screen'; m.userData.view = v;
    // Draco rounds positions to ~0.1 mm, the same gap the screen has over its bezel, so one triangle can sink behind it.
    // Lift the screen clear; 1.5 mm is invisible from any view.
    const ln = new THREE.Vector3().fromBufferAttribute(m.geometry.getAttribute('normal') as THREE.BufferAttribute, 0).multiplyScalar(0.0015);
    m.geometry.translate(ln.x, ln.y, ln.z);
    m.geometry.computeBoundingBox();
    const c = m.geometry.boundingBox!.getCenter(new THREE.Vector3()).applyMatrix4(m.matrixWorld);
    screenN[v] = new THREE.Vector3().fromBufferAttribute(m.geometry.getAttribute('normal') as THREE.BufferAttribute, 0)
      .applyMatrix3(new THREE.Matrix3().getNormalMatrix(m.matrixWorld)).normalize();
    CAM[v].look = [c.x, c.y, c.z];
    return tex;
  }
  let term: Terminal | null = null, termTex: THREE.CanvasTexture | null = null, typed = false;
  function setupScreens() {
    if (laptop) { const cv = Object.assign(document.createElement('canvas'), { width: 1600, height: 1028 }), t = setupScreen(laptop, 'about', cv); /* sized up front: the GPU keeps a texture's first size */ void paintAbout(cv, mobile).then(() => { t.needsUpdate = true; kick(0.3); }); }
    if (!monitor) return;
    term = new Terminal({
      open: (id) => { setTimeout(() => setView('top'), 500); setTimeout(() => focusOn('project', id), 1700); },
      view: (v) => setTimeout(() => setView(v), 900),
      lamp: () => lampSwitch(),
      mail: () => { setTimeout(() => setView('contact'), 900); setTimeout(() => o.onPick({ kind: 'mail', id: 'mail' }), 2200); },
      poke: (pid) => { setView('desk'); setTimeout(() => poke(pid), 700); },
      sky: (ph) => setSky(ph === 'auto' ? phaseNow() : ph),
    }, () => { if (termTex) { termTex.needsUpdate = true; kick(0); } });
    termTex = setupScreen(monitor, 'monitor', term.canvas);
    void document.fonts.load('400 27px GeistMono').then(() => term!.draw());
    // the cursor blinks only up close: each blink re-uploads a 1792 px canvas and its mipmaps, a visible hitch while
    // the camera moves, for a 15 px cursor nobody can see from across the desk
    blink = setInterval(() => { if (!document.hidden && view === 'monitor' && !intro && term) { term.cursor = !term.cursor; term.draw(); } }, 600);
    // someone is at the desk: it types a first command by itself unless you beat it to it
    setTimeout(() => { if (!typed && term) void term.demo('whoami', () => sfx.key()); }, 5600);
  }
  let blink = 0 as unknown as ReturnType<typeof setInterval>;

  function drawerOf(n: THREE.Object3D | null): THREE.Object3D | null {
    n = n?.parent ?? null;
    while (n) { if (n.userData.kind === 'drawer') return n; n = n.parent; }
    return null;
  }

  // ---------- camera ----------
  function aim(v: View) {
    const c = CAM[v], asp = camera.aspect;
    const k = asp < 1.2 ? Math.min(2.1, 1.25 / asp) * (v === 'contact' ? 0.62 : 1) : 1; // portrait screens step back; contact stays close to the phone
    wantLook.set(...c.look);
    if ((v === 'about' || v === 'monitor') && screenN[v]) {
      // close enough that the screen fills the frame, with a little desk around it
      const [sw, sh] = SCREEN_SIZE[v];
      const hf = Math.atan(Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2) * asp);
      const vf = THREE.MathUtils.degToRad(camera.fov) / 2;
      const d = Math.min(1.4, Math.max(0.26, (sw * 0.62) / Math.tan(hf), (sh * 0.78) / Math.tan(vf))); // fit width and height
      wantPos.copy(wantLook).addScaledVector(screenN[v], d).add(v3.set(0, 0.015, 0));
      return;
    }
    const dx = asp < 1.2 && (v === 'top' || v === 'badges') ? 0.15 : 0;
    wantPos.set(...c.pos).sub(wantLook).multiplyScalar(k).add(wantLook);
    if (v === 'desk') {
      // the drawers are what you came for: keep both labels and the monitor's top in frame, whatever the screen's shape
      wantLook.y = asp > 1.2 ? 0.06 : wantLook.y;
      const dir = v3.copy(wantPos).sub(wantLook).normalize(), d0 = wantPos.distanceTo(wantLook), vf = THREE.MathUtils.degToRad(camera.fov) / 2 * 0.9;
      const pts = [new THREE.Vector3(-0.6, -0.34, 0.47), new THREE.Vector3(0.05, NOTE_Y + 0.03, NOTE_Z)]; // the drawers' labels and the notes on the wall
      let d = d0;
      for (; d < d0 * 2.2; d += 0.02) {
        const eye = wantLook.clone().addScaledVector(dir, d), f = wantLook.clone().sub(eye).normalize();
        const up = new THREE.Vector3().crossVectors(new THREE.Vector3().crossVectors(f, camera.up), f).normalize();
        if (pts.every((p) => { const r = p.clone().sub(eye); return Math.abs(Math.atan2(r.dot(up), r.dot(f))) < vf; })) break;
      }
      wantPos.copy(wantLook).addScaledVector(dir, d);
    }
    wantLook.x += dx; wantPos.x += dx;
    if (asp < 1.2 && v !== 'desk') { wantLook.y += v === 'contact' ? -0.115 : 0.2; wantLook.z -= v === 'contact' ? 0 : 0.08; } // contact: phone up top, the compose card below // portrait: drawer in the lower half, text above it
  }
  // ---------- the room keeps the visitor's hours: daylight at the window by day, dusk at either end, the city at night
  type Phase = 'day' | 'dusk' | 'night';
  const phaseNow = (): Phase => { const h = new Date().getHours(); return h >= 8 && h < 17 ? 'day' : (h >= 6 && h < 8) || (h >= 17 && h < 19) ? 'dusk' : 'night'; };
  let daylight = 0, dayWant = 0, nightMap: THREE.Texture | null = null;
  const skies: Partial<Record<Phase, THREE.Texture>> = {};
  function glassMap(t?: THREE.Texture) { // the window's picture, whichever material it ended up with
    const m = glassMesh?.material as (THREE.ShaderMaterial & THREE.MeshStandardMaterial) | undefined; if (!m) return null;
    const cur: THREE.Texture | null = m.uniforms?.map?.value ?? m.emissiveMap ?? m.map ?? null;
    if (t) { if (m.uniforms?.map) m.uniforms.map.value = t; else { if (m.emissiveMap) m.emissiveMap = t; if (m.map) m.map = t; m.needsUpdate = true; } }
    return cur;
  }
  function paintSky(ph: 'day' | 'dusk', w: number, h: number) {
    const cv = Object.assign(document.createElement('canvas'), { width: w, height: h }), g = cv.getContext('2d')!;
    const sky = g.createLinearGradient(0, 0, 0, h);
    if (ph === 'day') { sky.addColorStop(0, '#6FA6DE'); sky.addColorStop(0.6, '#BCD6EC'); sky.addColorStop(1, '#E8EEF0'); }
    else { sky.addColorStop(0, '#2A3666'); sky.addColorStop(0.45, '#9A6A8A'); sky.addColorStop(0.75, '#F2956A'); sky.addColorStop(1, '#F8C88E'); }
    g.fillStyle = sky; g.fillRect(0, 0, w, h);
    const sun = g.createRadialGradient(w * 0.72, h * (ph === 'day' ? 0.22 : 0.78), 0, w * 0.72, h * (ph === 'day' ? 0.22 : 0.78), w * 0.35);
    sun.addColorStop(0, ph === 'day' ? 'rgba(255,252,235,.95)' : 'rgba(255,214,150,.95)'); sun.addColorStop(1, 'rgba(255,240,210,0)');
    g.fillStyle = sun; g.fillRect(0, 0, w, h);
    g.filter = `blur(${Math.round(w / 90)}px)`; // soft clouds
    for (let i = 0; i < 7; i++) {
      g.fillStyle = ph === 'day' ? 'rgba(255,255,255,.55)' : 'rgba(255,190,170,.35)';
      const cx = ((i * 0.37) % 1) * w, cy = h * (0.12 + (i % 3) * 0.1);
      for (let k = 0; k < 4; k++) { g.beginPath(); g.ellipse(cx + k * w * 0.04, cy + (k % 2) * h * 0.015, w * 0.07, h * 0.03, 0, 0, 7); g.fill(); }
    }
    g.filter = 'none';
    let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    [[0.55, ph === 'day' ? '#BCC9D6' : '#6A4E6E', 0.05], [0.68, ph === 'day' ? '#9AABBC' : '#3A2C46', 0.35]].forEach(([top, col, lit]) => {
      for (let x = 0; x < w;) {
        const bw = w * (0.05 + rnd() * 0.07), bh = h * (1 - (top as number)) * (0.45 + rnd() * 0.75);
        g.fillStyle = col as string; g.fillRect(x, h - bh, bw, bh);
        if (ph === 'dusk') for (let y = h - bh + 8; y < h - 6; y += 14) for (let xx = x + 6; xx < x + bw - 6; xx += 12) if (rnd() < (lit as number)) { g.fillStyle = 'rgba(255,200,120,.85)'; g.fillRect(xx, y, 5, 7); }
        x += bw + w * 0.005;
      }
    });
    const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.flipY = nightMap?.flipY ?? false; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter;
    return t;
  }
  function setSky(ph: Phase) {
    nightMap ??= glassMap();
    const img = nightMap?.image as { width?: number; height?: number } | undefined;
    const t = ph === 'night' ? nightMap : (skies[ph] ??= paintSky(ph, img?.width ?? 1024, img?.height ?? 768));
    if (t) glassMap(t);
    dayWant = ph === 'day' ? 1 : ph === 'dusk' ? 0.45 : 0; kick(1);
  }

  function poke(pid: string) {
    const d = dyns.find((x) => x.pid === pid); if (!d) return;
    d.body.wakeUp();
    d.body.applyImpulse(new CANNON.Vec3((Math.random() - 0.5) * 0.08, 0.32, -0.05), new CANNON.Vec3(0, 0.05, 0)); sfx.impact('plastic', 0.6);
    kick(2);
  }
  function setView(v: View) {
    skipIntro();
    if (focus) unfocus();
    if (v === view) return;
    view = v; aim(v); o.onView(v);
    if (v !== 'monitor') term?.note({ desk: 'cd ~', top: 'cd ~/drawers/work', badges: 'cd ~/drawers/badges', contact: 'open messages.app', about: 'open about.md' }[v as string] ?? '');
    if (v !== 'contact' && chat) chat.mesh.visible = false;
    const want: Record<string, number> = { top: v === 'top' ? OPEN : 0, badges: v === 'badges' ? OPEN : 0 };
    for (const d of drawers) openDrawer(d, want[d.id] ?? 0);
    if (v === 'contact') setTimeout(() => buzzPhone(), 700);
    kick(1.6);
  }
  function openDrawer(d: Drawer, t: number) {
    if (Math.abs(d.target - t) < 0.01) return;
    if (t > d.target) sfx.drawer(true);
    d.target = t;
  }
  // ponytail: contents ride along by position, not friction: sleeping bodies stay put otherwise and fall when the floor leaves
  function carry(d: Drawer, dz: number) {
    const p = d.body.position;
    for (const x of dyns) {
      const b = x.body.position;
      if (grab?.d === x || Math.abs(b.x - p.x) > 0.33 || b.y < p.y - 0.02 || b.y > p.y + 0.14 || Math.abs(b.z - p.z) > 0.23) continue;
      b.z += dz; x.node.position.z = b.z;
    }
    p.z += dz;
  }
  let buzzUntil = 0;
  function buzzPhone() {
    const d = dyns.find((x) => x.pid === 'mail');
    if (!d) return;
    sfx.buzz(); buzzUntil = performance.now() + 900; d.body.wakeUp(); kick(1.2);
  }

  // ---------- the contact phone as a chat: what the visitor writes on the page shows up on it as they type ----------
  let chat: { mesh: THREE.Mesh; cv: HTMLCanvasElement; tex: THREE.CanvasTexture } | null = null;
  function wrap(g: CanvasRenderingContext2D, text: string, max: number) {
    const lines: string[] = [];
    for (const para of text.split('\n')) {
      let line = '';
      for (const w of para.split(' ')) {
        const t = line ? line + ' ' + w : w;
        if (g.measureText(t).width > max && line) { lines.push(line); line = w; } else line = t;
      }
      lines.push(line);
    }
    return lines;
  }
  function draft(dr: Draft) {
    const node = dyns.find((x) => x.pid === 'mail')?.node;
    if (!node) return;
    if (!dr) { if (chat) chat.mesh.visible = false; kick(0.1); return; }
    if (!chat) {
      const cv = document.createElement('canvas'); cv.width = 600; cv.height = 1272;
      const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(0.066, 0.14).rotateX(-Math.PI / 2),
        new THREE.MeshBasicMaterial({ map: tex, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 }));
      mesh.position.y = 0.0101; node.add(mesh); chat = { mesh, cv, tex };
    }
    const { cv } = chat, g = cv.getContext('2d')!, W = cv.width, H = cv.height;
    const F = '-apple-system, "SF Pro Text", Inter, system-ui, sans-serif';
    g.fillStyle = '#0c0d10'; g.fillRect(0, 0, W, H);
    const d = new Date();
    g.fillStyle = '#fff'; g.font = `600 30px ${F}`; g.textBaseline = 'middle';
    g.fillText(d.getHours() + ':' + String(d.getMinutes()).padStart(2, '0'), 48, 44);
    // header: who you are writing to
    g.fillStyle = '#16181c'; g.fillRect(0, 84, W, 128);
    g.fillStyle = '#E8A15A'; g.beginPath(); g.arc(88, 148, 38, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#16181c'; g.font = `700 30px ${F}`; g.textAlign = 'center'; g.fillText('DS', 88, 149); g.textAlign = 'left';
    g.fillStyle = '#fff'; g.font = `600 32px ${F}`; g.fillText('Danishpreet Singh', 144, 134);
    g.fillStyle = '#8b8f97'; g.font = `400 24px ${F}`; g.fillText('Amritsar · email', 144, 170);
    // his greeting, then the visitor's message as it is typed
    const bubble = (lines: string[], right: boolean, y: number, fill: string, ink: string, size = 30) => {
      g.font = `400 ${size}px ${F}`;
      const lh = size * 1.32, bw = Math.max(...lines.map((l) => g.measureText(l).width)) + 48, bh = lines.length * lh + 32;
      const x = right ? W - 36 - bw : 36;
      g.fillStyle = fill; g.beginPath(); g.roundRect(x, y, bw, bh, 30); g.fill();
      g.fillStyle = ink; lines.forEach((l, i) => g.fillText(l, x + 24, y + 16 + lh * (i + 0.5)));
      return y + bh;
    };
    g.font = `400 30px ${F}`;
    let y = bubble(wrap(g, 'Hi! Hiring for React Native or React? Tell me about it.', W * 0.62), false, 250, '#23262c', '#e9e7e2') + 26;
    const text = dr.text.trim();
    if (text) {
      g.font = `400 30px ${F}`;
      let lines = wrap(g, text, W * 0.62);
      if (lines.length > 14) lines = [...lines.slice(0, 13), lines[13].slice(0, 22) + '…'];
      y = bubble(lines, true, y, '#E8A15A', '#1a1206');
      g.fillStyle = '#8b8f97'; g.font = `400 22px ${F}`; g.textAlign = 'right';
      g.fillText(dr.sent ? 'Delivered ✓✓' : (dr.name.trim() ? '— ' + dr.name.trim() : 'Draft'), W - 40, y + 28); g.textAlign = 'left';
    } else {
      // typing dots while the box is empty
      g.fillStyle = '#23262c'; g.beginPath(); g.roundRect(W - 36 - 130, y, 130, 70, 30); g.fill();
      g.fillStyle = '#8b8f97'; for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(W - 36 - 98 + i * 32, y + 35, 9, 0, Math.PI * 2); g.fill(); }
    }
    // the input bar and home bar
    g.fillStyle = '#16181c'; g.beginPath(); g.roundRect(30, H - 150, W - 60, 76, 38); g.fill();
    g.fillStyle = '#5d616a'; g.font = `400 26px ${F}`; g.fillText('Write on the page →', 62, H - 112);
    g.fillStyle = '#fff'; g.beginPath(); g.roundRect(W / 2 - 70, H - 34, 140, 9, 5); g.fill();
    chat.tex.needsUpdate = true; chat.mesh.visible = true;
    if (dr.sent) buzzPhone();
    kick(0.1);
  }

  // ---------- pointer: grab, throw, pull, click ----------
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
  const plane = new THREE.Plane(), hit = new THREE.Vector3();
  // the chair turns on its gas lift: drag it round, or click for a spin that runs down
  let chair: THREE.Object3D | null = null, chairVel = 0, chairDrag: null | { x: number; t: number; v: number } = null;
  let grab: null | { d: Dyn; c: CANNON.PointToPointConstraint; hand: CANNON.Body; y: number; lifted: boolean } = null;
  let pull: null | { d: Drawer; z: number; t0: number } = null;
  let down: null | { x: number; y: number; t: number; target: THREE.Object3D | null; id: number } = null;
  let parX = 0, parY = 0;

  function setNdc(e: PointerEvent) {
    const r = canvas.getBoundingClientRect();
    ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
  }
  function onDown(e: PointerEvent) {
    sfx.unlock();
    if (intro) { skipIntro(); return; }
    setNdc(e);
    const hits = ray.intersectObjects(scene.children, true);
    const h = hits.find((x) => (x.object as THREE.Mesh).isMesh && (x.object as THREE.Mesh).visible);
    const target = h ? kindOf(h.object) : null;
    down = { x: e.clientX, y: e.clientY, t: performance.now(), target, id: e.pointerId };
    if (focus) { if (target === focus.node) { spinFrom = e.clientX - focus.spin * 260; canvas.setPointerCapture(e.pointerId); } return; } // while something is held up, the room is out of reach
    if (!h || !target) return;
    canvas.setPointerCapture(e.pointerId);
    const kind = target.userData.kind;
    if (kind === 'screen') return;
    if (kind === 'chair') { chairDrag = { x: e.clientX, t: performance.now(), v: 0 }; chairVel = 0; return; }
    if (kind === 'dyn') {
      const d = dyns.find((x) => x.node === target)!;
      const hand = new CANNON.Body({ mass: 0, type: CANNON.Body.STATIC, position: toVec(h.point) });
      hand.collisionResponse = false;
      world.addBody(hand);
      const pivot = d.body.pointToLocalFrame(toVec(h.point));
      const c = new CANNON.PointToPointConstraint(d.body, pivot, hand, new CANNON.Vec3(), d.body.mass * 60);
      world.addConstraint(c);
      d.body.wakeUp(); d.body.linearDamping = 0.6; d.body.angularDamping = 0.85;
      plane.set(new THREE.Vector3(0, 1, 0), -h.point.y);
      grab = { d, c, hand, y: h.point.y, lifted: false };
      sfx.pickup();
    } else if (kind === 'drawer') {
      const d = drawers.find((x) => x.node === target)!;
      plane.set(new THREE.Vector3(0, 1, 0), -h.point.y);
      pull = { d, z: h.point.z, t0: d.target };
      for (const x of drawers) if (x !== d) openDrawer(x, 0); // the other one shuts as this one moves
    }
    kick(1);
  }
  const LABEL: Record<string, string> = {
    profinwealth: 'ProfinWealth', wysely: 'Wysely', medsaver: 'MedSaver', snackjam: 'Snack Jam', promptinjection: 'Prompt Injection',
    threads: 'Threads clone', ycdir: 'YC Directory', mail: 'Message me', goku: 'Goku · poke him', luffy: 'Luffy · poke him',
    scriptbox: 'Scriptbox · 2023', ikior: 'Ikior · 2023', trainee: 'Trainee · 2024', engineer: 'Engineer · now', drawer_top: 'Work', drawer_badges: 'Experience',
  };
  let hoverAt = 0, hoverKey = '';
  function hover(e: PointerEvent) {
    const now = performance.now();
    if (now - hoverAt < 60) return; // a raycast per pointer event is wasted work; 16 a second is plenty for a label
    hoverAt = now;
    setNdc(e);
    const h = ray.intersectObjects(scene.children, true).find((x) => (x.object as THREE.Mesh).isMesh && x.object.visible);
    const t = h ? kindOf(h.object) : null;
    const k = t?.userData.kind, pid = t?.userData.pid as string | undefined;
    for (const n of notes) n.want = t === n.mesh ? 1 : 0;
    if (notes.some((n) => Math.abs(n.want - n.lift) > 0.01)) kick(0.6);
    const label = !t ? '' : k === 'chair' ? 'Spin the chair' : k === 'note' ? t.userData.label : k === 'screen' ? (t.userData.view === 'about' ? 'About me' : 'Terminal · type here') : k === 'lamp' ? (lampOn ? 'Lamp off' : 'Lamp on')
      : k === 'drawer' ? (LABEL[t.name] ?? 'Open') : pid ? LABEL[pid] ?? '' : k === 'dyn' ? 'Pick me up' : '';
    canvas.style.cursor = t ? (k === 'dyn' && !pid ? 'grab' : 'pointer') : '';
    if (label !== hoverKey || label) o.onHover(label ? { label, x: e.clientX, y: e.clientY } : null);
    hoverKey = label;
  }
  function onMove(e: PointerEvent) {
    const r = canvas.getBoundingClientRect();
    if (!mobile && !grab && !pull && !focus && e.pointerType === 'mouse') hover(e);
    else if (hoverKey) { hoverKey = ''; o.onHover(null); }
    if (!mobile || focus) { parX = ((e.clientX - r.left) / r.width - 0.5); parY = ((e.clientY - r.top) / r.height - 0.5); kick(0.4); }
    if (focus && spinFrom !== null) { focus.spin = (e.clientX - spinFrom) / 260; return; }
    if (chairDrag && chair) {
      const now = performance.now(), d = (e.clientX - chairDrag.x) * 0.012;
      chair.rotation.y += d; chairDrag.v = d / Math.max(0.008, (now - chairDrag.t) / 1000); chairDrag.x = e.clientX; chairDrag.t = now;
      if (Math.abs(d) > 0.01) sfx.creak(Math.min(1, Math.abs(d) * 8));
      kick(0.4); return;
    }
    if (!grab && !pull) return;
    setNdc(e);
    if (grab) {
      const moved = down && Math.hypot(e.clientX - down.x, e.clientY - down.y) > 6;
      if (moved && !grab.lifted) { grab.lifted = true; plane.constant = -Math.max(grab.y + 0.07, 0.09); } // carried above the desk top, so things come out of drawers
      if (ray.ray.intersectPlane(plane, hit)) {
        hit.x = THREE.MathUtils.clamp(hit.x, -0.95, 0.95); hit.z = THREE.MathUtils.clamp(hit.z, -0.4, 1.0);
        grab.hand.position.set(hit.x, hit.y, hit.z);
      }
    } else if (pull && ray.ray.intersectPlane(plane, hit)) {
      const t = THREE.MathUtils.clamp(pull.t0 + (hit.z - pull.z), 0, OPEN);
      pull.d.target = t;
    }
    kick(0.6);
  }
  function onUp(e: PointerEvent) {
    const click = down && Math.hypot(e.clientX - down.x, e.clientY - down.y) < 6 && performance.now() - down.t < 380;
    const target = down?.target ?? null;
    if (chairDrag) {
      chairVel = click ? (Math.random() < 0.5 ? -1 : 1) * 7 : THREE.MathUtils.clamp(chairDrag.v, -14, 14);
      chairDrag = null; sfx.creak(0.8); kick(1); down = null; return;
    }
    if (grab) {
      world.removeConstraint(grab.c); world.removeBody(grab.hand);
      grab.d.body.linearDamping = 0.05; grab.d.body.angularDamping = 0.3;
      grab = null;
    }
    if (pull) {
      sfx.sliding(0); const d = pull.d; pull = null;
      // a drawer pulled past halfway becomes the view (which shuts the other); one pushed back past halfway shuts
      if (!click) {
        if (d.target > OPEN / 2) { if (view !== d.id) setView(d.id as View); else openDrawer(d, OPEN); }
        else if (view === d.id) setView('desk'); else openDrawer(d, 0);
      }
    }
    if (focus) {
      if (click && target !== focus.node) unfocus();
      spinFrom = null; down = null; kick(1); return;
    }
    if (click && target) {
      const k = target.userData.kind, pid = target.userData.pid as string | undefined;
      if (k === 'dyn' && pid === 'mail') { if (view === 'contact') o.onPick({ kind: 'mail', id: pid }); else setView('contact'); } // first click walks over, the next one starts typing
      else if (k === 'dyn' && pid && PROJECT_ORDER.includes(pid)) focusOn('project', pid, target);
      else if (k === 'dyn' && (pid === 'goku' || pid === 'luffy')) {
        // poke a figure and it hops; push it harder and it falls over
        poke(pid);
      }
      else if (k === 'drawer') {
        // one drawer out at a time, and the view follows it, so the words and the way back always match what is open
        const d = drawers.find((x) => x.node === target)!;
        if (view !== d.id) setView(d.id as View); else if (d.target > OPEN / 2) setView('desk'); else openDrawer(d, OPEN);
      }
      else if (k === 'badge') focusOn('role', pid!);
      else if (k === 'note') { sfx.pickup(); setView(t0View(target)); }
      else if (k === 'lamp') lampSwitch();
      else if (k === 'screen') setView(view === target.userData.view ? 'desk' : target.userData.view);
    } else if (click && !target && view !== 'desk') {
      setView('desk'); // click or tap on nothing steps back, the same as it puts a held thing down
    } else if (!target && down && !mobile) {
      // a drag across empty space moves between views, like turning to look
      const dy = e.clientY - down.y;
      if (Math.abs(dy) > 60) step(dy < 0 ? 1 : -1);
    }
    down = null;
    kick(1.5);
  }
  // wheel and swipe step through the views
  let wheelAcc = 0, wheelAt = 0;
  function step(dir: number) {
    const i = Math.max(0, Math.min(VIEWS.length - 1, Math.max(0, VIEWS.indexOf(view)) + dir)); // the monitor sits beside the list
    setView(VIEWS[i]);
  }
  function onWheel(e: WheelEvent) {
    e.preventDefault();
    if (intro) { skipIntro(); return; }
    if (focus) return;
    const now = performance.now();
    if (now - wheelAt < 900) return;
    wheelAcc += e.deltaY;
    if (Math.abs(wheelAcc) > 50) { step(wheelAcc > 0 ? 1 : -1); wheelAcc = 0; wheelAt = now; }
  }
  let touchY = 0, touchHit = false;
  function onTouchStart(e: TouchEvent) { touchY = e.touches[0].clientY; touchHit = !!(down && down.target); }
  function onTouchEnd(e: TouchEvent) {
    const dy = e.changedTouches[0].clientY - touchY;
    if (!touchHit && Math.abs(dy) > 50) step(dy < 0 ? 1 : -1);
  }
  function onKey(e: KeyboardEvent) {
    if (e.target instanceof HTMLElement && /INPUT|TEXTAREA/.test(e.target.tagName)) return;
    if (focus) {
      if (e.key === 'Escape') unfocus();
      else if (e.key === 'ArrowRight') focusStep(1);
      else if (e.key === 'ArrowLeft') focusStep(-1);
      return;
    }
    if (term && view === 'monitor') {
      if (e.key === 'Escape') { setView('desk'); return; }
      if (term.key(e)) { e.preventDefault(); typed = true; sfx.unlock(); sfx.key(e.key === ' ' || e.key === 'Enter'); }
      return;
    }
    if (e.key === 'Escape' && view !== 'desk') { setView('desk'); return; }
    // start typing anywhere and it goes to the monitor, like sitting down at the keyboard
    if (term && e.key.length === 1 && e.key !== ' ' && !e.metaKey && !e.ctrlKey && !e.altKey) {
      typed = true; sfx.unlock(); setView('monitor'); term.key(e); sfx.key(); e.preventDefault(); return;
    }
    if (e.target instanceof HTMLElement && /BUTTON|A/.test(e.target.tagName) && e.key === ' ') return;
    if (e.key === 'ArrowDown' || e.key === 'PageDown') { e.preventDefault(); step(1); }
    if (e.key === 'ArrowUp' || e.key === 'PageUp') { e.preventDefault(); step(-1); }
  }

  // ---------- focus: a phone or a badge comes up to you ----------
  type Focus = {
    node: THREE.Object3D; parent: THREE.Object3D; dyn?: Dyn; kind: 'project' | 'role'; id: string;
    fromP: THREE.Vector3; fromQ: THREE.Quaternion; toP: THREE.Vector3; toQ: THREE.Quaternion; ctrl: THREE.Vector3;
    t: number; dir: 1 | -1; spin: number; arrived: boolean; power: number;
    screen?: THREE.Mesh; screenMat?: THREE.Material; media?: { tex: THREE.Texture; video?: HTMLVideoElement; mat: THREE.MeshBasicMaterial; draw: (now: number) => boolean };
  };
  let focus: Focus | null = null, spinFrom: number | null = null, focusLevel = 0;
  const leaving: Focus[] = [];
  const hero = new THREE.SpotLight(0xfff0dc, 0, 0, 0.45, 0.9, 2); scene.add(hero, hero.target);

  function nodeFor(kind: 'project' | 'role', id: string) {
    if (kind === 'role') return badges.find((b) => b.id === id)?.node;
    // a phone in the drawer; ProfinWealth has two, and the one face up is the better actor
    const c = dyns.filter((d) => d.pid === id);
    return (c.find((d) => d.node.name === 'lit') ?? c[0])?.node;
  }
  function focusOn(kind: 'project' | 'role', id: string, node = nodeFor(kind, id)) {
    if (!node || focus?.node === node) return;
    if (focus) { putBack(focus); focus = null; }
    const parent = node.parent!; scene.attach(node);
    const dyn = dyns.find((d) => d.node === node);
    if (dyn) {
      world.removeBody(dyn.body);
      for (const x of dyns) if (x !== dyn && x.body.position.distanceTo(dyn.body.position) < 0.3) x.body.wakeUp(); // whatever lay on it settles
    }
    // its face and size, in its own frame
    node.updateWorldMatrix(true, true);
    const inv = node.matrixWorld.clone().invert(), rel = new THREE.Matrix4(), box = new THREE.Box3();
    const face = new THREE.Vector3(0, 1, 0); let screen: THREE.Mesh | undefined;
    node.traverse((m) => {
      const mesh = m as THREE.Mesh; if (!mesh.isMesh) return;
      rel.multiplyMatrices(inv, mesh.matrixWorld); mesh.geometry.computeBoundingBox();
      box.union(mesh.geometry.boundingBox!.clone().applyMatrix4(rel));
      const nm = (mesh.material as THREE.Material).name ?? '';
      if (nm.endsWith('_scr') || nm.startsWith('card_')) {
        face.fromBufferAttribute(mesh.geometry.getAttribute('normal') as THREE.BufferAttribute, 0).applyMatrix3(new THREE.Matrix3().getNormalMatrix(rel)).normalize();
        if (nm.endsWith('_scr')) screen = mesh;
      }
    });
    // where it should be held: facing the camera, upright, filling most of the frame, off to one side for the words
    const fwd = new THREE.Vector3().subVectors(wantLook, wantPos).normalize();
    const right = new THREE.Vector3().crossVectors(fwd, camera.up).normalize(), up = new THREE.Vector3().crossVectors(right, fwd);
    const Lt0 = new THREE.Vector3(0, 0, -1), Lf = face.clone();
    let Lt = Lt0.sub(Lf.clone().multiplyScalar(Lt0.dot(Lf))).normalize(), Lx = new THREE.Vector3().crossVectors(Lt, Lf);
    if (kind === 'project' && LANDSCAPE.has(id)) { const t = Lt; Lt = Lx; Lx = t.negate(); } // turned a quarter: its top to the left
    const Wf = fwd.clone().negate(), Wx = new THREE.Vector3().crossVectors(up, Wf);
    const toQ = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(Wx, up, Wf))
      .multiply(new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(Lx, Lt, Lf)).invert());
    const size = box.getSize(new THREE.Vector3());
    const ext = (a: THREE.Vector3) => Math.abs(a.x) * size.x + Math.abs(a.y) * size.y + Math.abs(a.z) * size.z;
    const vf = THREE.MathUtils.degToRad(camera.fov) / 2, hf = Math.atan(Math.tan(vf) * camera.aspect), wide = camera.aspect > 1.1;
    const d = Math.max(ext(Lt) / (2 * Math.tan(vf) * (wide ? 0.64 : 0.46)), ext(Lx) / (2 * Math.tan(hf) * (wide ? 0.42 : 0.78)));
    const off = wide ? right.clone().multiplyScalar(2 * d * Math.tan(hf) * 0.2) : up.clone().multiplyScalar(2 * d * Math.tan(vf) * 0.17);
    const toP = wantPos.clone().addScaledVector(fwd, d).add(off).sub(box.getCenter(new THREE.Vector3()).applyQuaternion(toQ));
    const fromP = node.position.clone(), fromQ = node.quaternion.clone();
    const ctrl = fromP.clone().lerp(toP, 0.35).add(new THREE.Vector3(0, 0.16, 0));
    focus = { node, parent, dyn, kind, id, fromP, fromQ, toP, toQ, ctrl, t: 0, dir: 1, spin: 0, arrived: false, power: 0, screen };
    sfx.pickup();
    o.onFocus({ kind, id });
    kick(1);
  }
  function putBack(f: Focus) {
    f.dir = -1; f.spin = 0; stopMedia(f); leaving.push(f);
  }
  function unfocus() {
    if (!focus) return;
    putBack(focus); focus = null; spinFrom = null; o.onFocus(null); kick(1);
  }
  function focusStep(dir: number) {
    if (!focus) return;
    const list = focus.kind === 'project' ? PROJECT_ORDER.filter((id) => nodeFor('project', id)) : ROLE_ORDER;
    const i = (list.indexOf(focus.id) + dir + list.length) % list.length;
    focusOn(focus.kind, list[i]);
  }
  function animateFocus(f: Focus, dt: number, now: number) {
    f.t = THREE.MathUtils.clamp(f.t + (dt * f.dir) / 0.95, 0, 1);
    const e = ease(f.t), u = 1 - e;
    const n = f.node;
    n.position.set(0, 0, 0).addScaledVector(f.fromP, u * u).addScaledVector(f.ctrl, 2 * u * e).addScaledVector(f.toP, e * e);
    n.quaternion.slerpQuaternions(f.fromQ, f.toQ, ease(THREE.MathUtils.smoothstep(f.t, 0.1, 1)));
    if (f === focus && f.t === 1) {
      // held in a hand: it breathes a little and leans toward the pointer; drag spins it
      n.position.y += Math.sin(now / 900) * 0.002;
      const lean = new THREE.Quaternion().setFromEuler(new THREE.Euler(parY * 0.35, parX * 0.5 + f.spin * Math.PI, 0));
      const camQ = camera.quaternion;
      n.quaternion.copy(camQ).multiply(lean).multiply(camQ.clone().invert()).multiply(f.toQ);
      if (!f.arrived) { f.arrived = true; startMedia(f); }
    }
    if (f.media?.draw(now)) f.media.tex.needsUpdate = true;
    if (f.media && f.power < 1) { f.power = Math.min(1, f.power + dt * 2.2); f.media.mat.color.setScalar(f.power * f.power); }
    if (f.dir === -1 && f.t === 0) {
      f.parent.attach(n);
      if (f.dyn) {
        const b = f.dyn.body; n.getWorldPosition(v3); n.getWorldQuaternion(q);
        b.position.set(v3.x, v3.y, v3.z); b.quaternion.set(q.x, q.y, q.z, q.w); b.velocity.setZero(); b.angularVelocity.setZero();
        world.addBody(b); b.sleep();
      }
      leaving.splice(leaving.indexOf(f), 1);
      sfx.impact(f.kind === 'role' ? 'paper' : 'phone', 0.5);
    }
  }
  function startMedia(f: Focus) {
    const crop = CLIPS[f.id];
    if (!f.screen || !crop) return;
    // the screen is a canvas: the recording cropped and cover-fitted, with a status bar and home bar drawn over it
    f.screen.geometry.computeBoundingBox();
    const dims = f.screen.geometry.boundingBox!.getSize(new THREE.Vector3()).toArray().sort((p, q) => q - p);
    const H = 1100, W = Math.round(H * dims[1] / dims[0]), land = LANDSCAPE.has(f.id);
    const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
    const g = cv.getContext('2d')!;
    const video = document.createElement('video');
    Object.assign(video, { muted: true, loop: true, playsInline: true, crossOrigin: 'anonymous' });
    video.src = '/clips/' + f.id + (video.canPlayType('video/webm; codecs="vp9"') ? '.webm' : '.mp4');
    video.addEventListener('error', () => { if (video.src.endsWith('.webm')) { video.src = '/clips/' + f.id + '.mp4'; void video.play().catch(() => {}); } }, { once: true });
    void video.play().catch(() => {});
    const SB = land ? 0 : 76; // the status bar's strip; the app starts below it, as on a real phone
    let light = true, bar = '#000', lastSample = 0;
    const draw = (now: number) => {
      if (video.readyState < 2) return false;
      const vw = video.videoWidth, vh = video.videoHeight;
      const sx = crop[0] * vw, sy = crop[1] * vh, sw = (crop[2] - crop[0]) * vw, sh = (crop[3] - crop[1]) * vh;
      // landscape content lies across the portrait canvas, rotated so it reads upright on the turned phone
      const tw = land ? H : W, th = land ? W : H - SB, k = Math.max(tw / sw, th / sh);
      const cw = tw / k, ch = th / k;
      g.save();
      if (land) g.setTransform(0, 1, -1, 0, W, 0);
      g.imageSmoothingQuality = 'high';
      g.drawImage(video, sx + (sw - cw) / 2, land ? sy + (sh - ch) / 2 : sy, cw, ch, 0, SB, tw, th); // apps keep their header: trim the bottom
      g.restore();
      if (!land) {
        if (now - lastSample > 300) { // the bar takes the app's top colour; dark ink on light apps, light on dark
          const px = g.getImageData(0, SB + 2, W, 1).data, c = [0, 0, 0];
          for (let i = 0; i < px.length; i += 4) { c[0] += px[i]; c[1] += px[i + 1]; c[2] += px[i + 2]; }
          const [r, gg, b] = c.map((v) => Math.round(v / W));
          bar = `rgb(${r},${gg},${b})`; light = r * 0.3 + gg * 0.59 + b * 0.11 < 150; lastSample = now;
        }
        g.fillStyle = bar; g.fillRect(0, 0, W, SB);
        const ink = light ? '#fff' : '#111', d = new Date();
        g.fillStyle = ink; g.font = '600 30px -apple-system, "SF Pro Text", Inter, system-ui, sans-serif'; g.textBaseline = 'middle';
        g.fillText(d.getHours() + ':' + String(d.getMinutes()).padStart(2, '0'), 44, 38);
        const x = W - 44; // battery, wifi, signal from the right
        g.strokeStyle = ink; g.lineWidth = 2.4; g.globalAlpha = 0.9;
        g.beginPath(); g.roundRect(x - 44, 27, 40, 22, 6); g.stroke(); g.globalAlpha = 1;
        g.beginPath(); g.roundRect(x - 40, 31, 28, 14, 3); g.fill();
        g.fillRect(x - 2, 34, 3, 8);
        for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(x - 76, 48, 6 + i * 7, -Math.PI * 0.75, -Math.PI * 0.25); g.lineWidth = 4; g.stroke(); }
        for (let i = 0; i < 4; i++) g.fillRect(x - 128 + i * 9, 46 - i * 5 - 4, 6, i * 5 + 6);
        g.globalAlpha = 0.85; g.beginPath(); g.roundRect(W / 2 - 70, H - 22, 140, 8, 4); g.fill(); g.globalAlpha = 1;
      }
      return true;
    };
    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace; tex.flipY = false; tex.anisotropy = 4;
    const mat = new THREE.MeshBasicMaterial({ map: tex, toneMapped: false, color: 0x000000, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 });
    f.screenMat = f.screen.material as THREE.Material; f.screen.material = mat;
    f.media = { tex, video, mat, draw }; f.power = 0;
  }
  function stopMedia(f: Focus) {
    if (!f.media || !f.screen) return;
    f.screen.material = f.screenMat!;
    f.media.video?.pause(); f.media.video?.removeAttribute('src'); f.media.video?.load();
    f.media.tex.dispose(); f.media.mat.dispose(); f.media = undefined;
  }

  // the menu, on the wall above the monitor: sticky notes. Hover lifts one off the wall, click goes there
  const notes: { mesh: THREE.Mesh; lift: number; want: number }[] = [], noteMats: THREE.MeshBasicMaterial[] = [];
  let noteWaveAt = -99; // when the notes last waved, to say "these are the menu"
  const t0View = (n: THREE.Object3D) => n.userData.view as View;
  function makeNotes() {
    const S = 0.125;
    const list: [View, string, string, number, number][] = [
      ['about', 'About\nme', '#F2CF4E', -0.19, -0.06], ['top', 'My\nwork', '#F09AB0', -0.045, 0.045],
      ['badges', 'Experience', '#8FD3A8', 0.1, -0.03], ['contact', 'Contact\nme', '#8DB9EC', 0.245, 0.07],
    ];
    const geo = new THREE.PlaneGeometry(S * 1.25, S * 1.25).translate(0, -S * 0.56, 0); // hinged at the top edge, where the pin is
    const hand = `'Bradley Hand','Segoe Print','Chalkboard SE','Comic Sans MS',cursive`;
    for (const [v, text, col, x, rz] of list) {
      const cv = Object.assign(document.createElement('canvas'), { width: 320, height: 320 }), g = cv.getContext('2d')!;
      const o0 = 32, w = 256; // the note, with room round it for its shadow
      g.shadowColor = 'rgba(0,0,0,.5)'; g.shadowBlur = 20; g.shadowOffsetY = 10;
      g.fillStyle = col; g.beginPath(); g.moveTo(o0, o0); g.lineTo(o0 + w, o0); g.lineTo(o0 + w, o0 + w - 12); g.quadraticCurveTo(o0 + w * 0.6, o0 + w + 8, o0, o0 + w); g.closePath(); g.fill();
      g.shadowColor = 'transparent';
      const sh = g.createLinearGradient(0, o0, 0, o0 + w); sh.addColorStop(0, 'rgba(0,0,0,.1)'); sh.addColorStop(0.14, 'rgba(0,0,0,0)'); sh.addColorStop(0.82, 'rgba(0,0,0,0)'); sh.addColorStop(1, 'rgba(0,0,0,.12)');
      g.fillStyle = sh; g.fill();
      // the words, as big as they fit
      g.fillStyle = '#1C1B17'; g.textAlign = 'center'; g.textBaseline = 'middle';
      const lines = text.split('\n');
      let fs = 72; g.font = `700 ${fs}px ${hand}`;
      const widest = Math.max(...lines.map((l) => g.measureText(l).width));
      fs = Math.min(fs, Math.floor(fs * 208 / widest)); g.font = `700 ${fs}px ${hand}`;
      lines.forEach((l, i) => g.fillText(l, o0 + w / 2, o0 + w / 2 + 14 + (i - (lines.length - 1) / 2) * fs * 1.02));
      // a red pushpin at the top
      const px = o0 + w / 2, py = o0 + 22;
      g.fillStyle = 'rgba(0,0,0,.35)'; g.beginPath(); g.ellipse(px + 6, py + 8, 15, 9, 0, 0, 7); g.fill();
      const pg = g.createRadialGradient(px - 5, py - 5, 2, px, py, 15); pg.addColorStop(0, '#FF8A7A'); pg.addColorStop(0.5, '#D9362B'); pg.addColorStop(1, '#8E1A14');
      g.fillStyle = pg; g.beginPath(); g.arc(px, py, 15, 0, 7); g.fill();
      const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
      const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, toneMapped: false });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(x, NOTE_Y, NOTE_Z); mesh.rotation.z = rz; mesh.renderOrder = 2;
      mesh.userData = { kind: 'note', view: v, label: { about: 'About me', top: 'My work', badges: 'Experience', contact: 'Contact' }[v as string] };
      scene.add(mesh); noteMats.push(mat); notes.push({ mesh, lift: 0, want: 0 });
    }
  }

  // fairy lights over the window and a bias light behind the monitor: drawn here, not baked, so they glow and twinkle
  let fairy: { update: (t: number, day: number, dim: number) => void } | null = null;
  function glowTex(stops: [number, string][]) {
    const cv = Object.assign(document.createElement('canvas'), { width: 64, height: 64 }), g = cv.getContext('2d')!;
    const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32); for (const [p, c] of stops) gr.addColorStop(p, c);
    g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
    const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; return t;
  }
  function makeLights() {
    // the string: swags along the top of the window frame, then down both sides
    const Z = -0.528, L = -1.05, Rt = -0.39, T = 0.985, pts: THREE.Vector3[] = [];
    const swags = 3, per = 9;
    for (let s = 0; s < swags; s++) for (let i = 0; i < per; i++) {
      const u = i / per, x = L + (Rt - L) * ((s + u) / swags);
      pts.push(new THREE.Vector3(x, T - Math.sin(u * Math.PI) * 0.055, Z));
    }
    for (const [x, dir] of [[L, -1], [Rt, 1]] as const) for (let i = 1; i <= 6; i++) pts.push(new THREE.Vector3(x + dir * 0.012 * Math.sin(i * 1.7), T - i * 0.075, Z));
    const wire = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts.slice(0, swags * per).concat([new THREE.Vector3(Rt, T, Z)])), new THREE.LineBasicMaterial({ color: 0x1a1712 }));
    wire.raycast = () => {}; scene.add(wire);
    const n = pts.length, pos = new Float32Array(n * 3), col = new Float32Array(n * 3), ph = Array.from({ length: n }, () => Math.random() * 6.28);
    pts.forEach((p, i) => p.toArray(pos, i * 3));
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
    const mat = new THREE.PointsMaterial({ size: 0.05, map: glowTex([[0, 'rgba(255,250,235,1)'], [0.12, 'rgba(255,214,140,.95)'], [0.35, 'rgba(255,170,80,.35)'], [1, 'rgba(255,150,60,0)']]),
      vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false });
    const bulbs = new THREE.Points(geo, mat); bulbs.raycast = () => {}; bulbs.renderOrder = 3; scene.add(bulbs);
    // bias light: a soft glow on the wall round the back of the monitor
    const bias = new THREE.Mesh(new THREE.PlaneGeometry(1.05, 0.66), new THREE.MeshBasicMaterial({
      map: glowTex([[0, 'rgba(130,140,255,.85)'], [0.45, 'rgba(110,110,255,.35)'], [1, 'rgba(90,90,255,0)']]), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
    bias.position.set(0.05, 0.3, -0.587); bias.raycast = () => {}; scene.add(bias);
    const biasMat = bias.material as THREE.MeshBasicMaterial;
    fairy = {
      update(t, day, dimK) {
        const k = (1 - 0.6 * day) * (0.55 + 0.45 * dimK);
        for (let i = 0; i < n; i++) { const b = k * (0.62 + 0.38 * Math.sin(t * (0.9 + (i % 5) * 0.23) + ph[i])); col[i * 3] = b; col[i * 3 + 1] = b; col[i * 3 + 2] = b; }
        geo.attributes.color.needsUpdate = true;
        biasMat.opacity = (0.75 - 0.45 * day) * (0.5 + 0.5 * dimK);
      },
    };
  }

  function makeBlobs() {
    const cv = document.createElement('canvas'); cv.width = cv.height = 128;
    const g = cv.getContext('2d')!; g.filter = 'blur(10px)'; g.fillStyle = '#000';
    g.beginPath(); g.roundRect(26, 26, 76, 76, 14); g.fill();
    blobTex = new THREE.CanvasTexture(cv);
    const geo = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
    for (const d of dyns) {
      const sh = d.body.shapes[0] as CANNON.Box; if (!sh?.halfExtents) continue;
      const he = sh.halfExtents;
      const mat = new THREE.MeshBasicMaterial({ map: blobTex, color: 0x000000, transparent: true, depthWrite: false, opacity: 0, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4 });
      const mesh = new THREE.Mesh(geo, mat); mesh.renderOrder = 1; scene.add(mesh);
      // the drawn square is the middle 60% of the canvas: scale so its core matches the footprint, and the blur spills past it
      blobs.push({ d, mesh, hx: he.x / 0.3, hz: he.z / 0.3, base: d.pid ? 0.7 : 0.55, key: '' });
    }
    updateBlobs(true);
  }
  const rayRes = new CANNON.RaycastResult(), rayA = new CANNON.Vec3(), rayB = new CANNON.Vec3();
  function updateBlobs(force = false) {
    for (const b of blobs) {
      const n = b.d.node, p = n.position, key = p.x.toFixed(4) + p.y.toFixed(4) + p.z.toFixed(4) + n.quaternion.y.toFixed(3);
      if (!force && key === b.key) continue;
      b.key = key;
      const he = (b.d.body.shapes[0] as CANNON.Box).halfExtents;
      rayA.set(p.x, p.y - he.y - 0.002, p.z); rayB.set(p.x, p.y - 1, p.z);
      rayRes.reset();
      const hit = b.d.body.world ? b.d.body.world.raycastClosest(rayA, rayB, { skipBackfaces: true }, rayRes) : false;
      const m = b.mesh.material as THREE.MeshBasicMaterial;
      if (!hit) { m.opacity = 0; continue; }
      const gap = rayA.y - rayRes.hitPointWorld.y;
      m.opacity = b.base * THREE.MathUtils.clamp(1 - gap / 0.1, 0, 1);
      b.mesh.position.set(p.x, rayRes.hitPointWorld.y + 0.0006, p.z);
      // follow its turn on the table: the yaw of its long side
      v3.set(1, 0, 0).applyQuaternion(n.quaternion); b.mesh.rotation.y = Math.atan2(-v3.z, v3.x);
      const k = 1 + gap * 6; // lifted, the shadow spreads and fades
      b.mesh.scale.set(b.hx * k, 1, b.hz * k);
    }
  }

  function startIntro() {
    const bulbP = lamp.position.clone(), endP = wantPos.clone(), endL = wantLook.clone();
    const fig = dyns.find((d) => d.pid === 'goku')?.node.position ?? new THREE.Vector3(0.45, 0.1, -0.2);
    const p0 = bulbP.clone().add(v3.set(-0.07, -0.05, 0.2)), l0 = bulbP.clone().add(v3.set(0, -0.03, 0));
    const p1 = fig.clone().add(v3.set(0.12, 0.07, 0.24)), l1 = fig.clone().add(v3.set(-0.02, 0.07, 0));
    const pm = p1.clone().lerp(endP, 0.55).add(v3.set(0, 0.06, 0)), lm = l1.clone().lerp(endL, 0.7);
    intro = { t: 0, pos: new THREE.CatmullRomCurve3([p0, p1, pm, endP], false, 'centripetal'), look: new THREE.CatmullRomCurve3([l0, l1, lm, endL], false, 'centripetal'), clicked: false };
    camPos.copy(p0); camLook.copy(l0);
    kick(INTRO_HOLD + INTRO_MOVE + 0.5);
  }
  function skipIntro() {
    if (!intro) return;
    if (!intro.clicked) { lampOn = true; }
    intro = null; noteWaveAt = performance.now() / 1000 + 1.2; kick(3); // the normal camera ease carries it the rest of the way
  }
  const ambientWanted = () => !!ambient && !document.hidden && (view === 'desk' || view === 'about' || view === 'monitor' || view === 'contact' || !!focus);

  // ---------- loop: runs only while something is moving ----------
  let raf = 0, last = 0, activeUntil = 0, slow = 0;
  function kick(sec = 1) {
    if (ambTimer) { clearTimeout(ambTimer); ambTimer = 0; }
    activeUntil = Math.max(activeUntil, performance.now() + sec * 1000);
    if (!raf && !disposed) { last = performance.now(); raf = requestAnimationFrame(frame); }
  }
  function frame(now: number) {
    raf = 0;
    const gap = now - last, dt = Math.min(0.05, gap / 1000); last = now;
    // drawers chase their target; contents ride along on friction
    let busy = false, moved = false; // moved: something casting a shadow changed place, not just the camera or a light level
    for (const d of drawers) {
      const want = d.z0 + d.target, cur = d.body.position.z, gap = want - cur;
      if (Math.abs(gap) > 0.0006) {
        const v = THREE.MathUtils.clamp(gap * 9, -1.1, 1.1), dz = THREE.MathUtils.clamp(v * dt, -Math.abs(gap), Math.abs(gap));
        carry(d, dz); d.moving = true; busy = moved = true;
        if (pull?.d === d) sfx.sliding(Math.abs(v));
      } else if (d.moving) {
        carry(d, want - cur); d.moving = false;
        if (d.target === 0) sfx.drawer(false);
      }
    }
    if (performance.now() < buzzUntil) {
      const d = dyns.find((x) => x.pid === 'mail');
      if (d) { d.body.applyImpulse(new CANNON.Vec3((Math.random() - 0.5) * 0.004, 0.006, (Math.random() - 0.5) * 0.004), new CANNON.Vec3(0, 0, 0)); busy = moved = true; }
    }
    world.step(1 / 120, dt, 4);
    for (const d of drawers) d.node.position.z = d.body.position.z;
    for (const x of dyns) {
      if (x.body.sleepState === CANNON.Body.SLEEPING) continue;
      busy = moved = true;
      x.node.position.set(x.body.position.x, x.body.position.y, x.body.position.z);
      x.node.quaternion.set(x.body.quaternion.x, x.body.quaternion.y, x.body.quaternion.z, x.body.quaternion.w);
      if (x.body.position.y < -2) { x.body.position.set(0.2, 0.3, 0.1); x.body.velocity.setZero(); }
    }
    // something held up: it flies, the room dims around it, a key light finds it
    if (focus) { animateFocus(focus, dt, now); busy = moved = true; }
    for (const f of [...leaving]) { animateFocus(f, dt, now); busy = moved = true; }
    const fw = focus ? 1 : 0;
    if (Math.abs(focusLevel - fw) > 0.003) { focusLevel += (fw - focusLevel) * Math.min(1, dt * 4); busy = true; }
    if (focus) {
      hero.position.copy(camera.position).add(v3.set(-0.25, 0.35, 0.1)); hero.target.position.copy(focus.node.position);
    }
    hero.intensity = (focus?.kind === 'role' ? 2.2 : 4) * focusLevel;
    // lamp fades rather than snaps, like a filament
    const lw = lampOn ? 1 : 0, ft = now / 1000 - flickAt;
    if (lampOn && ft >= 0 && ft < FLICK[FLICK.length - 1][0]) { // stuttering: the level jumps, a filament doesn't ease
      let lv = 0; for (const [at, l] of FLICK) if (ft >= at) lv = l;
      lampLevel = lv; busy = true;
    } else if (Math.abs(lampLevel - lw) > 0.003) { lampLevel += (lw - lampLevel) * Math.min(1, dt * 14); busy = true; }
    const dim = 1 - 0.72 * focusLevel;
    if (Math.abs(daylight - dayWant) > 0.003) { daylight += (dayWant - daylight) * Math.min(1, dt * 3); busy = true; }
    lamp.intensity = 45 * lampLevel * dim; drawerFill.intensity = 5 * dim; hemi.intensity = (0.12 + 0.55 * daylight) * dim; heater.intensity = 1.6 * dim; scene.environmentIntensity = (0.07 + 0.3 * daylight) * dim * (envIsHdri ? ENV_GAIN : 1);
    moon.intensity = 1.1 + 3 * daylight; moon.color.setHex(0x9fb8ff).lerp(dayCol, daylight);
    // the bake was lit by the lamp; daylight lifts the floor under it, so the room is never black by day
    const base = 0.18 + 0.34 * daylight;
    for (const bm of bakeMats) if (bm.map) bm.color.setScalar((base + (1 - base) * lampLevel) * dim);
    if (bulb) bulb.emissiveIntensity = 2.5 * lampLevel + 0.02;
    for (const l of lanyards) if (l.update(dt)) busy = moved = true;
    if (chair && !chairDrag && Math.abs(chairVel) > 0.02) { chair.rotation.y += chairVel * dt; chairVel *= Math.exp(-dt * 1.6); busy = true; }
    if (fairy) fairy.update(now / 1000, daylight, dim);
    // notes: hover peels one off the wall; after the opening they lift in turn, once, so the eye finds the menu
    const wt = now / 1000 - noteWaveAt;
    notes.forEach((n, i) => {
      const ph = wt - i * 0.16, wave = ph > 0 && ph < 0.55 ? Math.sin((ph / 0.55) * Math.PI) * 0.8 : 0;
      const want = Math.max(n.want, wave);
      if (wave > 0) busy = true;
      if (Math.abs(want - n.lift) < 0.002) return;
      n.lift += (want - n.lift) * Math.min(1, dt * 12); busy = true;
      n.mesh.rotation.x = -0.45 * n.lift; n.mesh.position.z = NOTE_Z + 0.008 * n.lift;
    });
    for (const m of noteMats) m.color.setScalar((0.55 + 0.45 * lampLevel) * dim);
    // camera: the opening shot, or an ease toward the view with a little parallax from the pointer
    const tsec = now / 1000;
    if (intro) {
      intro.t += dt;
      if (!intro.clicked && intro.t > INTRO_HOLD) { intro.clicked = true; lampSwitch(true); }
      const u = THREE.MathUtils.clamp((intro.t - INTRO_HOLD) / INTRO_MOVE, 0, 1), e = ease(u);
      intro.pos.getPoint(e, camPos); intro.look.getPoint(e, camLook);
      if (u >= 1) { intro = null; noteWaveAt = now / 1000 + 0.3; }
      busy = true;
    } else {
      const k = 1 - Math.exp(-dt * 3.2);
      camPos.lerp(wantPos, k); camLook.lerp(wantLook, k);
    }
    const amb = ambientWanted();
    camera.position.copy(camPos).add(v3.set(parX * 0.05, -parY * 0.03, 0).multiplyScalar(1 - focusLevel)); // held objects lean instead
    if (amb && !intro) camera.position.add(v3.set(Math.sin(tsec * 0.5) * 0.0016, Math.sin(tsec * 0.77) * 0.0011, 0).multiplyScalar(1 - focusLevel)); // someone is sitting here, breathing
    camera.lookAt(camLook);
    if (camPos.distanceToSquared(wantPos) > 1e-7) busy = true;
    if (grab || pull) busy = moved = true;
    if (ambient) ambient.update(tsec, lampLevel * (1 - 0.5 * focusLevel), camera);
    for (const w of wakers) {
      const ph = (tsec + w.off) % 24; // every 24 s, a 4 s glow
      w.mat.emissiveIntensity = w.base * (0.55 + 0.75 * Math.max(0, Math.sin(Math.min(1, Math.max(0, (ph - 20) / 4)) * Math.PI)));
    }
    if (moved) updateBlobs();
    if (moved || shadowDirty) { renderer.shadowMap.needsUpdate = true; shadowDirty = false; }
    renderer.render(scene, camera);
    // a slow GPU gets fewer pixels: sustained slow frames while things move step the resolution down, never up
    if (busy && !document.hidden) {
      slow = gap > 30 && gap < 400 ? slow + 1 : Math.max(0, slow - 1);
      if (slow > 24 && renderer.getPixelRatio() <= 1 && !low) { low = true; lamp.castShadow = false; slow = 0; } // already at 1x and still slow: drop the shadow map too
      else if (slow > 24 && renderer.getPixelRatio() > 1) {
        renderer.setPixelRatio(Math.max(1, renderer.getPixelRatio() - 0.25)); slow = 0;
        renderer.setSize(canvas.clientWidth, canvas.clientHeight, false); ambient?.resize(renderer.domElement.height, camera.fov);
      }
    }
    if (busy || performance.now() < activeUntil) raf = requestAnimationFrame(frame);
    else if (amb) ambTimer = window.setTimeout(() => { ambTimer = 0; if (!raf && !disposed) { last = performance.now(); raf = requestAnimationFrame(frame); } }, low ? 66 : mobile ? 50 : 33);
  }

  function resize() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.fov = w / h < 1 ? 50 : 36;
    camera.updateProjectionMatrix();
    aim(view); if (!intro) { camPos.copy(wantPos); camLook.copy(wantLook); }
    ambient?.resize(renderer.domElement.height, camera.fov);
    kick(0.3);
  }
  if (import.meta.env.DEV) Object.assign(window, { __desk: { renderer, scene, lamp, heater, glow, drawerFill, kick, world, dyns, drawers, camera, setView, focusOn, get term() { return term; }, get dbg() { return { low, ambient: !!ambient, ambTimer, view, intro: !!intro, focus: !!focus, raf, wanted: ambientWanted() }; } } });
  const ro = new ResizeObserver(resize); ro.observe(canvas);
  canvas.addEventListener('pointerdown', onDown);
  canvas.addEventListener('pointermove', onMove);
  canvas.addEventListener('pointerup', onUp);
  canvas.addEventListener('pointercancel', onUp);
  canvas.addEventListener('wheel', onWheel, { passive: false });
  canvas.addEventListener('touchstart', onTouchStart, { passive: true });
  canvas.addEventListener('touchend', onTouchEnd, { passive: true });
  addEventListener('keydown', onKey);
  const onVis = () => { if (!document.hidden) kick(0.5); };
  document.addEventListener('visibilitychange', onVis);
  resize();

  return {
    setView,
    focusStep, draft,
    unfocus,
    run: (cmd: string) => { typed = true; term?.run(cmd); },
    dispose() {
      disposed = true; clearInterval(blink); clearTimeout(ambTimer);
      lanyards.forEach((l) => l.dispose()); ambient?.dispose(); blobTex?.dispose();
      cancelAnimationFrame(raf); ro.disconnect();
      canvas.removeEventListener('pointerdown', onDown); canvas.removeEventListener('pointermove', onMove);
      canvas.removeEventListener('pointerup', onUp); canvas.removeEventListener('pointercancel', onUp);
      canvas.removeEventListener('wheel', onWheel); canvas.removeEventListener('touchstart', onTouchStart); canvas.removeEventListener('touchend', onTouchEnd);
      removeEventListener('keydown', onKey); document.removeEventListener('visibilitychange', onVis);
      if (focus) stopMedia(focus);
      scene.traverse((m) => {
        const mesh = m as THREE.Mesh;
        if (!mesh.isMesh) return;
        mesh.geometry.dispose();
        for (const mt of ([] as THREE.Material[]).concat(mesh.material)) {
          for (const v of Object.values(mt)) if (v instanceof THREE.Texture) v.dispose();
          mt.dispose();
        }
      });
      envTex.dispose(); pmrem.dispose(); draco.dispose(); renderer.dispose();
    },
  };
}
