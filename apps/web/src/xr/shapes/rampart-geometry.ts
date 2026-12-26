/**
 * The walls of a plan as a mason would build them (`wall-geometry.ts` holds where they stand and the plain ones of the miniature): a
 * leaning foot, courses of rubble, a string course on corbels, a walk behind merlons and arrow slits, round towers with their own crown
 * under a roof of slates, a pointed arch over every street, a lintel over the metro. One mesh a wall, a matter to each surface.
 * Plate units; a wall unit is ten metres.
 */
import { BufferAttribute, BufferGeometry, Color } from 'three';
import type { City, CityWall } from '@/engine/city';
import type { LoopLine, RailLine } from '@/engine/transit';
import { Builder, DAY_TONE } from './ground-builder';
import { MATTER, MATTER_ATTRIBUTE } from './matter-shading';
import { loopTunnels, tunnels, wallSegments } from './wall-geometry';

const STONE = new Color('#b3a78f');
const FOOT = new Color('#8f8774');
const DRESSED = new Color('#c9bfa8');
const WALK = new Color('#9a917e');
const SLIT = new Color('#17150f');
const SLATE = new Color('#5b4a45');
const OAK = new Color('#4c3a28');
/** Half width of the narrowest merlon spacing, height of the parapet, of the merlons on it. */
const MERLON = 0.13;
const PARAPET = 0.1;
const TOOTH = 0.1;
const TOWER_SIDES = 28;

type P = readonly [number, number, number];

/** One side of a quad, seen from the side its corners turn counter-clockwise on. */
function face(b: Builder, p: readonly [P, P, P, P], c: Color): void {
  const [i, j, k, l] = p.map(([x, y, z]) => b.vertex(x, y, z, c)) as [number, number, number, number];
  b.indices.push(i, j, k, i, k, l);
}

/** A block on a leaning frame: `at(u, v)` gives the ground point `u` along the wall and `v` outward. */
type Frame = (u: number, v: number) => readonly [number, number];
function block(b: Builder, at: Frame, u0: number, u1: number, v0: number, v1: number, y0: number, y1: number, c: Color, top = c): void {
  const p = (u: number, v: number, y: number): P => {
    const [x, z] = at(u, v);
    return [x, y, z];
  };
  face(b, [p(u0, v1, y0), p(u1, v1, y0), p(u1, v1, y1), p(u0, v1, y1)], c);
  face(b, [p(u1, v0, y0), p(u0, v0, y0), p(u0, v0, y1), p(u1, v0, y1)], c);
  face(b, [p(u1, v1, y0), p(u1, v0, y0), p(u1, v0, y1), p(u1, v1, y1)], c);
  face(b, [p(u0, v0, y0), p(u0, v1, y0), p(u0, v1, y1), p(u0, v0, y1)], c);
  face(b, [p(u0, v1, y1), p(u1, v1, y1), p(u1, v0, y1), p(u0, v0, y1)], top);
  face(b, [p(u0, v0, y0), p(u1, v0, y0), p(u1, v1, y0), p(u0, v1, y0)], c);
}

/** A drum between two rings; `r1 = 0` closes it into a cone. */
function drum(b: Builder, x: number, z: number, r0: number, y0: number, r1: number, y1: number, c: Color): void {
  for (let i = 0; i < TOWER_SIDES; i += 1) {
    const [a, d] = [(i / TOWER_SIDES) * Math.PI * 2, ((i + 1) / TOWER_SIDES) * Math.PI * 2];
    face(b, [[x + Math.cos(d) * r0, y0, z + Math.sin(d) * r0], [x + Math.cos(a) * r0, y0, z + Math.sin(a) * r0], [x + Math.cos(a) * r1, y1, z + Math.sin(a) * r1], [x + Math.cos(d) * r1, y1, z + Math.sin(d) * r1]], c);
  }
}

function tower(b: Builder, x: number, z: number, r: number, h: number): void {
  b.kind = MATTER.rubble;
  drum(b, x, z, r * 1.16, 0, r, h * 0.16, FOOT);
  drum(b, x, z, r, h * 0.16, r, h, STONE);
  const crown = h + 0.16;
  // Machicolation: corbels under a wider crown.
  drum(b, x, z, r, h - 0.1, r * 1.16, h, DRESSED);
  drum(b, x, z, r * 1.16, h, r * 1.16, crown, STONE);
  const teeth = Math.max(8, Math.round((Math.PI * 2 * r * 1.16) / MERLON));
  for (let i = 0; i < teeth; i += 1) {
    const a = (i / teeth) * Math.PI * 2;
    const [cos, sin] = [Math.cos(a), Math.sin(a)];
    const half = (Math.PI * r * 1.16) / teeth;
    const at: Frame = (u, v) => [x + cos * v - sin * u, z + sin * v + cos * u];
    block(b, (u, v) => at(-u, v), -half * 0.55, half * 0.55, r * 1.02, r * 1.16, crown, crown + TOOTH, STONE, DRESSED);
    if (i % 2 === 0) block(b, (u, v) => at(-u, v), -half * 0.3, half * 0.3, r * 0.98, r * 1.17, h - 0.13, h - 0.03, DRESSED);
    if (i % 4 === 0) for (let y = h * 0.3; y < h - 0.3; y += 0.62) {
      block(b, (u, v) => at(-u, v), -0.028, 0.028, r * 0.98, r * 1.012, y, y + 0.17, DRESSED);
      b.kind = MATTER.plain;
      block(b, (u, v) => at(-u, v), -0.009, 0.009, r * 0.98, r * 1.02, y + 0.02, y + 0.15, SLIT);
      b.kind = MATTER.rubble;
    }
  }
  drum(b, x, z, r * 1.02, crown, 0, crown, WALK);
  // A lantern room and its roof of slates, an eave below it.
  drum(b, x, z, r * 0.8, crown, r * 0.8, crown + 0.24, STONE);
  b.kind = MATTER.tile;
  drum(b, x, z, r * 1.02, crown + 0.2, r * 0.42, crown + 0.2 + r * 1.35, SLATE);
  drum(b, x, z, r * 0.42, crown + 0.2 + r * 1.35, 0, crown + 0.2 + r * 2.5, SLATE);
  b.kind = MATTER.wood;
  drum(b, x, z, r * 0.8, crown + 0.2, r * 1.02, crown + 0.2, OAK);
  b.kind = MATTER.rubble;
}

/** Walls of `city`, inmost first: a geometry each (no index, flat normals, one matter a surface). */
export function buildRamparts(city: City, metro: readonly RailLine[] = [], loops: readonly LoopLine[] = []): { radius: number; geometry: BufferGeometry }[] {
  return city.walls.map((wall) => ({ radius: wall.radius + wall.amp, geometry: rampart(city, wall, metro, loops) }));
}

function rampart(city: City, wall: CityWall, metro: readonly RailLine[], loops: readonly LoopLine[]): BufferGeometry {
  const b = new Builder(DAY_TONE);
  b.kind = MATTER.rubble;
  const segs = wallSegments(city, wall);
  const n = segs.length;
  const h = wall.height;
  const half = wall.thick / 2;
  const everyTower = Math.max(2, Math.round((wall.tower * 1.35) / 0.9));
  // Trains may pass where a street does: the arch springs above them.
  const rails = [...metro, ...loops].map((l) => (l.height + 0.42) * city.transitScale);
  const spring = Math.min(h - 0.4, Math.max(h * 0.4, 0.55, ...rails));
  segs.forEach((s, i) => {
    const [dx, dz] = [s.x1 - s.x0, s.z1 - s.z0];
    const len = Math.hypot(dx, dz) || 1;
    const [ux, uz] = [dx / len, dz / len];
    const at: Frame = (u, v) => [s.x0 + ux * u + uz * v, s.z0 + uz * u - ux * v]; // v outward
    const p = (u: number, v: number, y: number): P => {
      const [x, z] = at(u, v);
      return [x, y, z];
    };
    const along: Frame = (u, v) => at(len - u, v); // a block is seen from outside when `u` runs clockwise round the town
    const out = (q: readonly [P, P, P, P], c: Color): void => face(b, [q[1], q[0], q[3], q[2]], c);
    const [a, e] = [-0.01, len + 0.01];
    const prev = segs[(i + n - 1) % n]!;
    if (!s.gate ? i % everyTower === 0 || prev.gate : !prev.gate) tower(b, s.x0, s.z0, half * 1.15 + 0.1, h * 1.04 + 0.05);
    let low = 0;
    if (s.gate) {
      if (spring <= 0.45) return; // a low wall leaves its gates open between two towers
      // The arch: a pointed one, its two halves meet in the middle of the run of gate segments.
      let first = i;
      while (segs[(first + n - 1) % n]!.gate && i - first < n) first -= 1;
      let last = i;
      while (segs[(last + 1) % n]!.gate && last - i < n) last += 1;
      const run = last - first + 1;
      const under = (u: number): number => {
        const t = Math.abs(((i - first + u / len) / run) * 2 - 1);
        return spring - 0.32 * Math.min(1, run * 0.6) * t ** 2.4;
      };
      const steps = 8;
      for (let k = 0; k < steps; k += 1) {
        const [u0, u1] = [(k / steps) * len, ((k + 1) / steps) * len];
        const [y0, y1] = [under(u0), under(u1)];
        for (const [v, flip] of [[half, false], [-half, true]] as const) {
          const q = [p(u0, v, y0), p(u1, v, y1), p(u1, v, h), p(u0, v, h)] as [P, P, P, P];
          (flip ? (c: Color) => face(b, q, c) : (c: Color) => out(q, c))(STONE);
          const w = v * 1.06; // dressed stones round the arch
          const r = [p(u0, w, y0), p(u1, w, y1), p(u1, w, y1 + 0.075), p(u0, w, y0 + 0.075)] as [P, P, P, P];
          (flip ? (c: Color) => face(b, r, c) : (c: Color) => out(r, c))(DRESSED);
        }
        out([p(u0, -half * 1.06, y0), p(u1, -half * 1.06, y1), p(u1, half * 1.06, y1), p(u0, half * 1.06, y0)], FOOT);
      }
    } else {
      // The leaning foot, then the two faces.
      low = Math.min(0.5, h * 0.2);
      for (const side of [1, -1] as const) {
        const f = (u0: number, u1: number, v0: number, v1: number, y0: number, y1: number, c: Color): void => {
          const q = [p(u0, v0 * side, y0), p(u1, v0 * side, y0), p(u1, v1 * side, y1), p(u0, v1 * side, y1)] as [P, P, P, P];
          if (side > 0) out(q, c);
          else face(b, q, c);
        };
        f(a, e, half * (side > 0 ? 1.3 : 1.1), half, 0, low, FOOT);
        f(a, e, half, half, low, h, STONE);
      }
      // Arrow slits, and a buttress in the middle of a long wall.
      for (let y = low + 0.25; y < h - 0.35; y += 0.8) {
        block(b, along, len * 0.5 - 0.03, len * 0.5 + 0.03, half * 0.9, half * 1.02, y, y + 0.2, DRESSED);
        b.kind = MATTER.plain;
        block(b, along, len * 0.5 - 0.01, len * 0.5 + 0.01, half * 0.9, half * 1.035, y + 0.025, y + 0.175, SLIT);
        b.kind = MATTER.rubble;
      }
      if (i % 2 === 0) block(b, along, len - 0.07, len + 0.07, half * 0.8, half * 1.55, 0, h * 0.7, STONE, DRESSED);
    }
    // String course on corbels, parapet, merlons outside; a low parapet inside; the walk between them.
    block(b, along, a, e, half * 0.9, half + 0.05, h - 0.05, h + PARAPET, STONE, DRESSED);
    for (let u = 0.06; u < len; u += 0.15) block(b, along, u, u + 0.045, half * 0.95, half + 0.045, h - 0.12, h - 0.05, DRESSED);
    const teeth = Math.max(1, Math.round(len / (MERLON * 1.7)));
    for (let k = 0; k < teeth; k += 1) {
      const u = ((k + 0.5) / teeth) * len;
      block(b, along, u - MERLON / 2, u + MERLON / 2, half * 0.9, half + 0.05, h + PARAPET, h + PARAPET + TOOTH, STONE, DRESSED);
    }
    block(b, along, a, e, -half - 0.02, -half + 0.03, h - 0.03, h + 0.06, STONE, DRESSED);
    out([p(a, half, h), p(e, half, h), p(e, -half, h), p(a, -half, h)], WALK);
  });
  b.kind = MATTER.rubble;
  tunnels(b, city, wall, metro);
  for (const loop of loops) loopTunnels(b, city, wall, loop);
  const packed = b.geometry();
  const g = packed.toNonIndexed();
  packed.dispose();
  g.deleteAttribute('aMat');
  // `aMat` is written only when a kind is set; every surface here has one.
  const matter = new Float32Array(b.indices.length);
  b.indices.forEach((v, i) => {
    matter[i] = b.kinds[v]!;
  });
  g.setAttribute(MATTER_ATTRIBUTE, new BufferAttribute(matter, 1));
  g.computeVertexNormals();
  g.computeBoundingSphere();
  return g;
}
