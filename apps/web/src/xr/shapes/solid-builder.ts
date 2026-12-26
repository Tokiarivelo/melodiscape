/**
 * Solids for structures made at run time (viaducts, pylons, stations): beams, pipes and sections pushed along a path, each face
 * with its own flat normal and each vertex with its matter (`matter-shading.ts`), so steel, concrete and glass answer the light
 * as they do on the authored models.
 */
import { BufferGeometry, Color, Float32BufferAttribute, Vector3 } from 'three';
import { MATTER, MATTER_ATTRIBUTE, type Matter } from './matter-shading';

export type P3 = readonly [number, number, number];
/** A place on a path: a point, the direction of travel and the direction across (both flat on the ground). */
export interface PathFrame {
  readonly x: number;
  readonly z: number;
  readonly tx: number;
  readonly tz: number;
  readonly nx: number;
  readonly nz: number;
}
export interface Finish {
  readonly color: Color;
  readonly matter: Matter;
}
export const finish = (hex: string, matter: Matter): Finish => ({ color: new Color(hex), matter });

const sub = (a: P3, b: P3): P3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross = (a: P3, b: P3): P3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a: P3, b: P3): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const unit = (a: P3): P3 => {
  const l = Math.hypot(...a) || 1;
  return [a[0] / l, a[1] / l, a[2] / l];
};
const plus = (a: P3, b: P3, k = 1): P3 => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];

export class SolidBuilder {
  private readonly positions: number[] = [];
  private readonly normals: number[] = [];
  private readonly colors: number[] = [];
  private readonly matters: number[] = [];
  private readonly indices: number[] = [];

  get triangles(): number {
    return this.indices.length / 3;
  }

  /** A flat polygon (convex), turned to face `out`. `normals` replaces the flat normal (round parts). */
  face(points: readonly P3[], out: P3, f: Finish, normals?: readonly P3[]): void {
    let n: P3 = [0, 0, 0];
    for (let i = 2; i < points.length; i += 1) n = plus(n, cross(sub(points[i - 1]!, points[0]!), sub(points[i]!, points[0]!)));
    if (Math.hypot(...n) < 1e-14) return;
    n = unit(n);
    const flip = dot(n, out) < 0;
    if (flip) n = [-n[0], -n[1], -n[2]];
    const base = this.positions.length / 3;
    points.forEach((p, i) => {
      this.positions.push(p[0], p[1], p[2]);
      const m = normals?.[i] ?? n;
      this.normals.push(m[0], m[1], m[2]);
      this.colors.push(f.color.r, f.color.g, f.color.b);
      this.matters.push(MATTER[f.matter]);
    });
    for (let i = 2; i < points.length; i += 1) this.indices.push(base, base + (flip ? i : i - 1), base + (flip ? i - 1 : i));
  }

  /** A box between two points, `w` across and `h` high, square to its own direction (`up` picks its roll). */
  beam(a: P3, b: P3, w: number, h: number, f: Finish, up: P3 = [0, 1, 0]): void {
    const d = unit(sub(b, a));
    const side = unit(cross(d, Math.abs(dot(d, up)) > 0.98 ? [1, 0, 0] : up));
    const top = cross(side, d);
    const at = (p: P3, s: number, t: number): P3 => plus(plus(p, side, (s * w) / 2), top, (t * h) / 2);
    const ring = [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const;
    for (let i = 0; i < 4; i += 1) {
      const [s0, t0] = ring[i]!;
      const [s1, t1] = ring[(i + 1) % 4]!;
      this.face([at(a, s0, t0), at(b, s0, t0), at(b, s1, t1), at(a, s1, t1)], plus(plus([0, 0, 0], side, s0 + s1), top, t0 + t1), f);
    }
    this.face(ring.map(([s, t]) => at(a, s, t)), [-d[0], -d[1], -d[2]], f);
    this.face(ring.map(([s, t]) => at(b, s, t)), d, f);
  }

  /** A round bar through points (radius per point when `r` is an array), with closed ends. */
  pipe(points: readonly P3[], r: number | readonly number[], f: Finish, sides = 8): void {
    const radius = (i: number): number => (typeof r === 'number' ? r : r[i]!);
    const rings = points.map((p, i) => {
      const d = unit(sub(points[Math.min(points.length - 1, i + 1)]!, points[Math.max(0, i - 1)]!));
      const side = unit(cross(d, Math.abs(d[1]) > 0.95 ? [1, 0, 0] : [0, 1, 0]));
      const top = cross(side, d);
      return Array.from({ length: sides }, (_, k) => {
        const a = (k / sides) * Math.PI * 2;
        const n = plus(plus([0, 0, 0], side, Math.cos(a)), top, Math.sin(a));
        return { n, p: plus(p, n, radius(i)) };
      });
    });
    for (let i = 1; i < rings.length; i += 1) {
      for (let k = 0; k < sides; k += 1) {
        const q = [rings[i - 1]![k]!, rings[i]![k]!, rings[i]![(k + 1) % sides]!, rings[i - 1]![(k + 1) % sides]!];
        this.face(q.map((v) => v.p), plus(q[0]!.n, q[2]!.n), f, q.map((v) => v.n));
      }
    }
    const last = rings.length - 1;
    this.face(rings[0]!.map((v) => v.p), sub(points[0]!, points[1]!), f);
    this.face(rings[last]!.map((v) => v.p), sub(points[last]!, points[last - 1]!), f);
  }

  /** A section (points `[across, height]`, any closed outline) pushed along a path; its ends are closed when `caps`. */
  sweep(path: readonly PathFrame[], section: ReadonlyArray<readonly [number, number]>, f: Finish, caps = false): void {
    let area = 0;
    section.forEach(([x, y], i) => {
      const [u, v] = section[(i + 1) % section.length]!;
      area += x * v - u * y;
    });
    const at = (p: PathFrame, [s, y]: readonly [number, number]): P3 => [p.x + p.nx * s, y, p.z + p.nz * s];
    section.forEach((a, i) => {
      const b = section[(i + 1) % section.length]!;
      const [os, oy] = area > 0 ? [b[1] - a[1], a[0] - b[0]] : [a[1] - b[1], b[0] - a[0]];
      for (let k = 1; k < path.length; k += 1) {
        const p = path[k - 1]!;
        const q = path[k]!;
        this.face([at(p, a), at(q, a), at(q, b), at(p, b)], [(p.nx + q.nx) * os, oy * 2, (p.nz + q.nz) * os], f);
      }
    });
    if (!caps) return;
    const first = path[0]!;
    const end = path[path.length - 1]!;
    this.face(section.map((s) => at(first, s)), [-first.tx, 0, -first.tz], f);
    this.face(section.map((s) => at(end, s)), [end.tx, 0, end.tz], f);
  }

  geometry(): BufferGeometry {
    const g = new BufferGeometry();
    g.setAttribute('position', new Float32BufferAttribute(this.positions, 3));
    g.setAttribute('normal', new Float32BufferAttribute(this.normals, 3));
    g.setAttribute('color', new Float32BufferAttribute(this.colors, 3));
    g.setAttribute(MATTER_ATTRIBUTE, new Float32BufferAttribute(this.matters, 1));
    g.setIndex(this.indices);
    g.computeBoundingSphere();
    return g;
  }
}

/** Rectangle section between two offsets and two heights. */
export const rect = (s0: number, s1: number, y0: number, y1: number): Array<readonly [number, number]> => [[s0, y0], [s1, y0], [s1, y1], [s0, y1]];

/** Unit direction between two ground points and the one across it, as a frame at the first. */
export function frameBetween(ax: number, az: number, bx: number, bz: number): PathFrame {
  const v = new Vector3(bx - ax, 0, bz - az).normalize();
  return { x: ax, z: az, tx: v.x, tz: v.z, nx: -v.z, nz: v.x };
}
