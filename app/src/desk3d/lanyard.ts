// A lanyard as a real rope: verlet points pinned at both ends to the badge's clip, lying on the drawer floor.
// Pick the badge up and the loop drags across the drawer and hangs under it; put it back and it falls in a new heap.
// It works in the drawer's own frame, so a sliding drawer costs nothing, and it sleeps once it stops moving.
import * as THREE from 'three';

const N = 46, ITER = 14, W = 0.016, TILE = W * (452 / 128); // the print repeats every strap-width × tile aspect
const G = -9.8, STEP = 1 / 90;

export class Lanyard {
  mesh: THREE.Mesh;
  private badge: THREE.Object3D;
  private space: THREE.Object3D;
  private p = new Float32Array(N * 3);
  private q = new Float32Array(N * 3);
  private seg: number;
  private floor: number;
  private box: THREE.Box3;
  private a0: THREE.Vector3; // clip anchors, in the badge's frame
  private a1: THREE.Vector3;
  private w0 = new THREE.Vector3();
  private w1 = new THREE.Vector3();
  private still = 0;
  private acc = 0;
  asleep = false;

  constructor(badge: THREE.Object3D, space: THREE.Object3D, path: number[], tex: THREE.Texture) {
    this.badge = badge; this.space = space;
    // the path comes from Blender in the badge's frame, Z up: turn it Y up like everything else glTF hands us
    const local: THREE.Vector3[] = [];
    for (let i = 0; i < path.length; i += 3) local.push(new THREE.Vector3(path[i], path[i + 2], -path[i + 1]));
    this.a0 = local[0].clone(); this.a1 = local[local.length - 1].clone();
    badge.updateWorldMatrix(true, false); space.updateWorldMatrix(true, false);
    const inSpace = local.map((v) => space.worldToLocal(v.clone().applyMatrix4(badge.matrixWorld)));
    const curve = new THREE.CatmullRomCurve3(inSpace, false, 'centripetal');
    const pts = curve.getSpacedPoints(N - 1);
    this.seg = curve.getLength() / (N - 1);
    this.box = new THREE.Box3().setFromPoints(pts).expandByVector(new THREE.Vector3(0.02, 0, 0.02));
    this.floor = Math.min(...pts.map((v) => v.y));
    pts.forEach((v, i) => { v.toArray(this.p, i * 3); v.toArray(this.q, i * 3); });

    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 2 * 3), 3));
    g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(N * 2 * 3), 3));
    const uv = new Float32Array(N * 2 * 2), idx: number[] = [];
    for (let i = 0; i < N; i++) {
      const u = (i * this.seg) / TILE;
      uv.set([u, 0, u, 1], i * 4);
      if (i < N - 1) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    }
    g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setIndex(idx);
    tex.wrapS = THREE.RepeatWrapping; tex.colorSpace = THREE.SRGBColorSpace;
    this.mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: tex, roughness: 0.72, side: THREE.DoubleSide }));
    this.mesh.castShadow = true; this.mesh.receiveShadow = true; this.mesh.frustumCulled = false;
    space.add(this.mesh);
    this.anchors();
    for (let i = 0; i < 120; i++) this.sim(); // settle before anyone sees it
    this.rebuild();
  }

  private anchors() {
    this.badge.updateWorldMatrix(true, false);
    this.w0.copy(this.a0).applyMatrix4(this.badge.matrixWorld); this.space.worldToLocal(this.w0);
    this.w1.copy(this.a1).applyMatrix4(this.badge.matrixWorld); this.space.worldToLocal(this.w1);
  }

  private sim() {
    const p = this.p, q = this.q, last = (N - 1) * 3;
    let moved = 0;
    for (let i = 3; i < last; i += 3) {
      const onFloor = p[i + 1] <= this.floor + 0.0004;
      const fr = onFloor ? 0.55 : 0.97; // cloth on wood stops quickly; in the air it swings
      const vx = (p[i] - q[i]) * fr, vy = (p[i + 1] - q[i + 1]) * 0.975, vz = (p[i + 2] - q[i + 2]) * fr;
      q[i] = p[i]; q[i + 1] = p[i + 1]; q[i + 2] = p[i + 2];
      p[i] += vx; p[i + 1] += vy + G * STEP * STEP; p[i + 2] += vz;
      moved = Math.max(moved, Math.abs(vx) + Math.abs(vy) + Math.abs(vz));
    }
    for (let k = 0; k < ITER; k++) {
      this.w0.toArray(p, 0); this.w1.toArray(p, last);
      for (let i = 0; i < last; i += 3) {
        const j = i + 3, dx = p[j] - p[i], dy = p[j + 1] - p[i + 1], dz = p[j + 2] - p[i + 2];
        const d = Math.hypot(dx, dy, dz) || 1e-6, f = (d - this.seg) / d / 2;
        const pin0 = i === 0, pin1 = j === last;
        const fi = pin0 ? 0 : pin1 ? 2 * f : f, fj = pin1 ? 0 : pin0 ? 2 * f : f;
        p[i] += dx * fi; p[i + 1] += dy * fi; p[i + 2] += dz * fi;
        p[j] -= dx * fj; p[j + 1] -= dy * fj; p[j + 2] -= dz * fj;
      }
      for (let i = 3; i < last; i += 3) {
        if (p[i + 1] < this.floor) p[i + 1] = this.floor;
        // near the floor the drawer's walls hold it in; in the air it hangs free
        if (p[i + 1] < this.floor + 0.05) {
          p[i] = THREE.MathUtils.clamp(p[i], this.box.min.x, this.box.max.x);
          p[i + 2] = THREE.MathUtils.clamp(p[i + 2], this.box.min.z, this.box.max.z);
        }
      }
    }
    return moved;
  }

  /** Advance by dt; returns whether it still needs frames. */
  update(dt: number) {
    const b0 = this.w0.clone(), b1 = this.w1.clone();
    this.anchors();
    const pulled = b0.distanceToSquared(this.w0) + b1.distanceToSquared(this.w1) > 1e-12;
    if (pulled) { this.asleep = false; this.still = 0; }
    if (this.asleep) return false;
    this.acc = Math.min(this.acc + dt, STEP * 6);
    let moved = 0;
    while (this.acc >= STEP) { moved = Math.max(moved, this.sim()); this.acc -= STEP; }
    this.rebuild();
    this.still = moved < 2e-5 && !pulled ? this.still + 1 : 0;
    if (this.still > 40) this.asleep = true;
    return true;
  }

  private rebuild() {
    const pos = this.mesh.geometry.getAttribute('position') as THREE.BufferAttribute;
    const nor = this.mesh.geometry.getAttribute('normal') as THREE.BufferAttribute;
    const p = this.p, t = new THREE.Vector3(), side = new THREE.Vector3(1, 0, 0), up = new THREE.Vector3(0, 1, 0), n = new THREE.Vector3(), c = new THREE.Vector3(), s2 = new THREE.Vector3();
    for (let i = 0; i < N; i++) {
      const a = Math.max(0, i - 1) * 3, b = Math.min(N - 1, i + 1) * 3;
      t.set(p[b] - p[a], p[b + 1] - p[a + 1], p[b + 2] - p[a + 2]).normalize();
      // lie flat where it can; where it hangs straight down, keep the last good side so it doesn't spin
      s2.crossVectors(t, up);
      if (s2.lengthSq() > 0.04) side.copy(s2.normalize());
      n.crossVectors(side, t).normalize();
      c.fromArray(p, i * 3).addScaledVector(n, 0.0007);
      pos.setXYZ(i * 2, c.x - side.x * W / 2, c.y - side.y * W / 2, c.z - side.z * W / 2);
      pos.setXYZ(i * 2 + 1, c.x + side.x * W / 2, c.y + side.y * W / 2, c.z + side.z * W / 2);
      nor.setXYZ(i * 2, n.x, n.y, n.z); nor.setXYZ(i * 2 + 1, n.x, n.y, n.z);
    }
    pos.needsUpdate = true; nor.needsUpdate = true;
  }

  dispose() { this.mesh.geometry.dispose(); (this.mesh.material as THREE.Material).dispose(); }
}
