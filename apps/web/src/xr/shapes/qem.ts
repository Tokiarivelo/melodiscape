/**
 * Quadric error edge collapse (Garland & Heckbert 1997), half-edge variant: a position always collapses onto one of its
 * neighbours, so no new vertex is made and every kept vertex keeps its colour, uv and normal. Positions are welded first
 * (flat-shaded models split every corner), a vertex moved to a neighbour position takes the copy there with the closest
 * colour and normal, open borders carry a perpendicular plane (silhouettes stay), and a collapse that would flip a
 * triangle is refused. Deterministic, O(n log n). Used by `lod.ts` for the `low` render tier.
 */
import type { BufferAttribute, BufferGeometry, InterleavedBufferAttribute } from 'three';

type Attr = BufferAttribute | InterleavedBufferAttribute;

/** Weight of the plane that keeps an open border in place (borders matter more than flat inner detail). */
const BORDER_WEIGHT = 8;
/** A collapse that turns a triangle's normal more than this (cosine) is refused. */
const MIN_NORMAL_DOT = 0.2;

class Heap {
  private cost: number[] = [];
  private data: number[][] = [];
  get size(): number {
    return this.cost.length;
  }
  push(cost: number, item: number[]): void {
    let i = this.cost.length;
    this.cost.push(cost);
    this.data.push(item);
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (this.cost[p]! <= cost) break;
      this.swap(i, p);
      i = p;
    }
  }
  pop(): number[] | undefined {
    const n = this.cost.length;
    if (n === 0) return undefined;
    const top = this.data[0]!;
    this.swap(0, n - 1);
    this.cost.pop();
    this.data.pop();
    let i = 0;
    for (;;) {
      const l = 2 * i + 1;
      const r = l + 1;
      let m = i;
      if (l < this.cost.length && this.cost[l]! < this.cost[m]!) m = l;
      if (r < this.cost.length && this.cost[r]! < this.cost[m]!) m = r;
      if (m === i) break;
      this.swap(i, m);
      i = m;
    }
    return top;
  }
  private swap(a: number, b: number): void {
    [this.cost[a], this.cost[b]] = [this.cost[b]!, this.cost[a]!];
    [this.data[a], this.data[b]] = [this.data[b]!, this.data[a]!];
  }
}

/** Triangle index of `geometry` reduced to at most `target` triangles (input `index` over its vertices). */
export function qemIndex(geometry: BufferGeometry, index: ArrayLike<number>, target: number): Uint32Array {
  const pos = geometry.attributes.position as Attr;
  const normal = geometry.attributes.normal as Attr | undefined;
  const color = geometry.attributes.color as Attr | undefined;
  geometry.computeBoundingBox();
  const box = geometry.boundingBox!;
  const size = Math.max(box.max.x - box.min.x, box.max.y - box.min.y, box.max.z - box.min.z) || 1;

  // Weld positions.
  const eps = size * 1e-5;
  const pidOf = new Int32Array(pos.count).fill(-1);
  const keyOf = new Map<string, number>();
  const px: number[] = [];
  const py: number[] = [];
  const pz: number[] = [];
  const verts: number[][] = [];
  for (let v = 0; v < pos.count; v += 1) {
    const x = pos.getX(v), y = pos.getY(v), z = pos.getZ(v);
    const key = `${Math.round(x / eps)},${Math.round(y / eps)},${Math.round(z / eps)}`;
    let p = keyOf.get(key);
    if (p === undefined) {
      p = px.length;
      keyOf.set(key, p);
      px.push(x);
      py.push(y);
      pz.push(z);
      verts.push([]);
    }
    pidOf[v] = p;
    verts[p]!.push(v);
  }
  const np = px.length;

  // Triangles (vertex ids), skipping those degenerate once welded.
  const tv: number[] = [];
  for (let t = 0; t + 2 < index.length; t += 3) {
    const a = index[t]!, b = index[t + 1]!, c = index[t + 2]!;
    const pa = pidOf[a]!, pb = pidOf[b]!, pc = pidOf[c]!;
    if (pa !== pb && pb !== pc && pa !== pc) tv.push(a, b, c);
  }
  const nt = tv.length / 3;
  const alive = new Uint8Array(nt).fill(1);
  let live = nt;
  if (live <= target) return Uint32Array.from(tv);
  const trisOf: number[][] = Array.from({ length: np }, () => []);
  for (let t = 0; t < nt; t += 1) for (let k = 0; k < 3; k += 1) trisOf[pidOf[tv[t * 3 + k]!]!]!.push(t);

  // Quadrics: 10 floats per position (symmetric 4x4).
  const Q = new Float64Array(np * 10);
  const addPlane = (p: number, a: number, b: number, c: number, d: number, w: number): void => {
    const terms = [a * a, a * b, a * c, a * d, b * b, b * c, b * d, c * c, c * d, d * d];
    for (let i = 0; i < 10; i += 1) Q[p * 10 + i] = Q[p * 10 + i]! + w * terms[i]!;
  };
  const faceNormal = (a: number, b: number, c: number, out: number[]): number => {
    const ux = px[b]! - px[a]!, uy = py[b]! - py[a]!, uz = pz[b]! - pz[a]!;
    const vx = px[c]! - px[a]!, vy = py[c]! - py[a]!, vz = pz[c]! - pz[a]!;
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    const len = Math.hypot(nx, ny, nz);
    out[0] = len ? nx / len : 0; out[1] = len ? ny / len : 0; out[2] = len ? nz / len : 0;
    return len / 2;
  };
  const n3 = [0, 0, 0];
  const edgeCount = new Map<number, number>();
  const edgeKey = (a: number, b: number) => (a < b ? a * np + b : b * np + a);
  for (let t = 0; t < nt; t += 1) {
    const p = [pidOf[tv[t * 3]!]!, pidOf[tv[t * 3 + 1]!]!, pidOf[tv[t * 3 + 2]!]!];
    const area = faceNormal(p[0]!, p[1]!, p[2]!, n3);
    const d = -(n3[0]! * px[p[0]!]! + n3[1]! * py[p[0]!]! + n3[2]! * pz[p[0]!]!);
    for (const q of p) addPlane(q, n3[0]!, n3[1]!, n3[2]!, d, area);
    for (let k = 0; k < 3; k += 1) {
      const key = edgeKey(p[k]!, p[(k + 1) % 3]!);
      edgeCount.set(key, (edgeCount.get(key) ?? 0) + 1);
    }
  }
  // Open borders: a plane through the edge, perpendicular to its triangle.
  for (let t = 0; t < nt; t += 1) {
    const p = [pidOf[tv[t * 3]!]!, pidOf[tv[t * 3 + 1]!]!, pidOf[tv[t * 3 + 2]!]!];
    faceNormal(p[0]!, p[1]!, p[2]!, n3);
    for (let k = 0; k < 3; k += 1) {
      const a = p[k]!, b = p[(k + 1) % 3]!;
      if (edgeCount.get(edgeKey(a, b)) !== 1) continue;
      const ex = px[b]! - px[a]!, ey = py[b]! - py[a]!, ez = pz[b]! - pz[a]!;
      let bx = ey * n3[2]! - ez * n3[1]!, by = ez * n3[0]! - ex * n3[2]!, bz = ex * n3[1]! - ey * n3[0]!;
      const len = Math.hypot(bx, by, bz);
      if (!len) continue;
      bx /= len; by /= len; bz /= len;
      const d = -(bx * px[a]! + by * py[a]! + bz * pz[a]!);
      const w = BORDER_WEIGHT * (ex * ex + ey * ey + ez * ez);
      addPlane(a, bx, by, bz, d, w);
      addPlane(b, bx, by, bz, d, w);
    }
  }

  const errorAt = (a: number, b: number, x: number, y: number, z: number): number => {
    const qa = a * 10, qb = b * 10;
    const q = (i: number) => Q[qa + i]! + Q[qb + i]!;
    return q(0) * x * x + 2 * q(1) * x * y + 2 * q(2) * x * z + 2 * q(3) * x + q(4) * y * y + 2 * q(5) * y * z + 2 * q(6) * y + q(7) * z * z + 2 * q(8) * z + q(9);
  };
  const ver = new Int32Array(np);
  const dead = new Uint8Array(np);
  const heap = new Heap();
  const pushEdge = (a: number, b: number): void => {
    const ab = errorAt(a, b, px[b]!, py[b]!, pz[b]!); // a moves onto b
    const ba = errorAt(a, b, px[a]!, py[a]!, pz[a]!); // b moves onto a
    if (ab <= ba) heap.push(ab, [a, b, ver[a]!, ver[b]!]);
    else heap.push(ba, [b, a, ver[b]!, ver[a]!]);
  };
  for (const key of edgeCount.keys()) pushEdge(Math.floor(key / np), key % np);

  // The copy of position `b` that vertex `v` turns into: closest colour and normal.
  const attrDistance = (v: number, w: number): number => {
    let d = 0;
    if (color) d += Math.abs(color.getX(v) - color.getX(w)) + Math.abs(color.getY(v) - color.getY(w)) + Math.abs(color.getZ(v) - color.getZ(w));
    if (normal) d += 1 - (normal.getX(v) * normal.getX(w) + normal.getY(v) * normal.getY(w) + normal.getZ(v) * normal.getZ(w));
    return d;
  };
  const copyAt = (v: number, b: number): number => {
    let best = verts[b]![0]!;
    let bestD = Infinity;
    for (const w of verts[b]!) {
      const d = attrDistance(v, w);
      if (d < bestD) {
        bestD = d;
        best = w;
      }
    }
    return best;
  };

  const before = [0, 0, 0];
  const after = [0, 0, 0];
  while (live > target && heap.size > 0) {
    const [a, b, va, vb] = heap.pop()!;
    if (dead[a!] || dead[b!] || ver[a!] !== va || ver[b!] !== vb) continue;
    // Refuse a collapse that flips a triangle that stays.
    let flips = false;
    for (const t of trisOf[a!]!) {
      if (!alive[t]) continue;
      const p = [pidOf[tv[t * 3]!]!, pidOf[tv[t * 3 + 1]!]!, pidOf[tv[t * 3 + 2]!]!];
      if (p.includes(b!)) continue;
      faceNormal(p[0]!, p[1]!, p[2]!, before);
      const keep = [px[a!]!, py[a!]!, pz[a!]!];
      px[a!] = px[b!]!; py[a!] = py[b!]!; pz[a!] = pz[b!]!;
      faceNormal(p[0]!, p[1]!, p[2]!, after);
      px[a!] = keep[0]!; py[a!] = keep[1]!; pz[a!] = keep[2]!;
      if (before[0]! * after[0]! + before[1]! * after[1]! + before[2]! * after[2]! < MIN_NORMAL_DOT) {
        flips = true;
        break;
      }
    }
    if (flips) continue;
    for (const t of trisOf[a!]!) {
      if (!alive[t]) continue;
      let hasB = false;
      for (let k = 0; k < 3; k += 1) if (pidOf[tv[t * 3 + k]!] === b) hasB = true;
      if (hasB) {
        alive[t] = 0;
        live -= 1;
        continue;
      }
      for (let k = 0; k < 3; k += 1) {
        const v = tv[t * 3 + k]!;
        if (pidOf[v] === a) tv[t * 3 + k] = copyAt(v, b!);
      }
      trisOf[b!]!.push(t);
    }
    for (let i = 0; i < 10; i += 1) Q[b! * 10 + i] = Q[b! * 10 + i]! + Q[a! * 10 + i]!;
    dead[a!] = 1;
    ver[b!] = ver[b!]! + 1;
    trisOf[b!] = trisOf[b!]!.filter((t) => alive[t]);
    const around = new Set<number>();
    for (const t of trisOf[b!]!) for (let k = 0; k < 3; k += 1) around.add(pidOf[tv[t * 3 + k]!]!);
    around.delete(b!);
    for (const n of around) pushEdge(b!, n);
  }
  const out: number[] = [];
  for (let t = 0; t < nt; t += 1) if (alive[t]) out.push(tv[t * 3]!, tv[t * 3 + 1]!, tv[t * 3 + 2]!);
  return Uint32Array.from(out);
}
