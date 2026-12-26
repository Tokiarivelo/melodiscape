/**
 * Shapes of the transit (`engine/transit.ts`) shared by the view and the editor: where the sleepers of a recipe lie, points along a
 * loop, and the simple train and cabin that stand in until the authored models have loaded (`build_transit.py`), built
 * around their own origin and moved by the view. The viaducts, stations, pylons and ropes are in `transit-structure.ts`.
 */
import { BufferGeometry, Color } from 'three';
import { BALLAST_TOP, CABIN_DROP, CAR_LENGTH, TRACK_OFFSET, TRAIN_CARS, loopFrame, loopVertex, type LoopLine, type RailLine } from '@/engine/transit';
import type { RailSpec } from '@/engine/city';
import { Builder, pyramid, ribbon, slab } from './ground-builder';

const RAIL = new Color('#4a4d55');
const ROOF = new Color('#d8d4c8');
const GLASS = new Color('#3b5266');
export const LINE_COLOR: Readonly<Record<'A' | 'B' | 'C', Color>> = { A: new Color('#d94b3a'), B: new Color('#2f9d63'), C: new Color('#3b74d6') };
const WHITE = new Color('#f1f1ee');
const STRIPE = new Color('#8c8c8c');
const ROPE = new Color('#3b3d44');
export const CABIN_COLORS: readonly Color[] = [new Color('#d03a2f'), new Color('#f0b429')];
/** Plate coordinates of a point `u` along a line, `off` across it, at height `y`. */
function onLine(line: RailLine, u: number, off: number): [number, number] {
  return line.axis === 'x' ? [u, line.at + off] : [line.at + off, u];
}

/** Most sleepers one line may place as a recipe (a long line spreads them wider rather than exceed it). */
export const MAX_TIES_PER_LINE = 1500;

/**
 * Where a sleeper recipe stands along a line: the plate position, the height of the rail bed and the instance size
 * (along, up, across; a recipe is normalised to a unit footprint and height 1). Spacing widens past `MAX_TIES_PER_LINE`.
 */
export function tieMatrices(line: RailLine, rail: RailSpec, scale: number): Array<{ x: number; y: number; z: number; sx: number; sy: number; sz: number }> {
  const spacing = Math.max(rail.tieSpacing, (2 * (line.to - line.from)) / MAX_TIES_PER_LINE);
  const out: Array<{ x: number; y: number; z: number; sx: number; sy: number; sz: number }> = [];
  const along = 0.018;
  const across = 2 * (rail.gauge + 0.015) * scale;
  for (let u = line.from + 0.03; u < line.to - 0.02; u += spacing) {
    for (const track of [-TRACK_OFFSET, TRACK_OFFSET]) {
      const [x, z] = onLine(line, u, track * scale);
      out.push({ x, y: (line.height + BALLAST_TOP) * scale, z, sx: line.axis === 'x' ? along : across, sy: 0.004 * scale, sz: line.axis === 'x' ? across : along });
    }
  }
  return out;
}

// ---- loop line (a closed polyline: ribbons instead of axis-aligned boxes) --------------------------------------------

export interface LoopSample {
  readonly x: number;
  readonly z: number;
  /** Unit normal times the miter factor: `position + normal * offset` keeps both edges of a bend joined. */
  readonly nx: number;
  readonly nz: number;
}

/** Points along the loop from arc `s0` to `s1` (> s0, may run past the seam): both ends and every vertex between. */
export function loopSamples(loop: LoopLine, s0: number, s1: number): LoopSample[] {
  const n = loop.pts.length - 1;
  const stops: Array<{ arc: number; vertex: number }> = [{ arc: s0, vertex: -1 }];
  for (let m = 0; m <= Math.ceil(s1 / loop.length); m += 1) {
    for (let j = 0; j < n; j += 1) {
      const arc = loop.cum[j]! + m * loop.length;
      if (arc > s0 + 1e-9 && arc < s1 - 1e-9) stops.push({ arc, vertex: j });
    }
  }
  stops.sort((a, b) => a.arc - b.arc);
  stops.push({ arc: s1, vertex: -1 });
  return stops.map(({ arc, vertex }) => {
    const f = vertex >= 0 ? { ...loopVertex(loop, vertex) } : { ...loopFrame(loop, arc), miter: 1 };
    return { x: f.x, z: f.z, nx: -Math.sin(f.angle) * f.miter, nz: Math.cos(f.angle) * f.miter };
  });
}

/** Sleepers of a loop as instance placements (`yaw` turns them to lie across the track). */
export function loopTieMatrices(loop: LoopLine, rail: RailSpec, scale: number): Array<{ x: number; y: number; z: number; sx: number; sy: number; sz: number; yaw: number }> {
  const spacing = Math.max(rail.tieSpacing, loop.length / MAX_TIES_PER_LINE);
  const across = 2 * (rail.gauge + 0.015) * scale;
  const out: Array<{ x: number; y: number; z: number; sx: number; sy: number; sz: number; yaw: number }> = [];
  for (let s = 0.03; s < loop.length - 0.02; s += spacing) {
    const f = loopFrame(loop, s);
    out.push({ x: f.x, y: (loop.height + BALLAST_TOP) * scale, z: f.z, sx: 0.018, sy: 0.004 * scale, sz: across, yaw: -f.angle });
  }
  return out;
}

/** One metro train (three cars with windows), centred on its origin, head toward +x, floor at y = 0. White and grey: the instance colour paints it in the colour of its line. */
export function buildTrainGeometry(): BufferGeometry {
  const b = new Builder({ gain: 1, tint: new Color('#ffffff'), tintAmount: 0 });
  const total = TRAIN_CARS * CAR_LENGTH;
  for (let k = 0; k < TRAIN_CARS; k += 1) {
    const cx = -total / 2 + (k + 0.5) * CAR_LENGTH;
    slab(b, cx, 0, CAR_LENGTH / 2 - 0.006, 0.058, 0.012, 0.1, WHITE); // body
    slab(b, cx, 0, CAR_LENGTH / 2 - 0.006, 0.0585, 0.06, 0.075, STRIPE); // the line stripe (darker than the body)
    slab(b, cx, 0, CAR_LENGTH / 2 - 0.03, 0.0592, 0.078, 0.094, GLASS); // window band
    slab(b, cx, 0, CAR_LENGTH / 2 - 0.006, 0.05, 0.1, 0.108, ROOF); // roof
    slab(b, cx, 0, CAR_LENGTH / 2 - 0.012, 0.05, 0.0, 0.012, RAIL); // bogies
  }
  // the nose: a darker, slightly lower block at the head, so the direction reads
  slab(b, total / 2 + 0.012, 0, 0.012, 0.05, 0.02, 0.09, GLASS);
  return b.geometry();
}

/** A cable car cabin hanging from its cable: the origin is the point on the cable. */
export function buildCabinGeometry(): BufferGeometry {
  const b = new Builder({ gain: 1, tint: new Color('#ffffff'), tintAmount: 0 });
  const colour = WHITE; // painted by the instance colour
  ribbon(b, [0, -CABIN_DROP + 0.002, 0], [0, 0, 0], 0.01, ROPE); // the hanger arm
  slab(b, 0, 0, 0.012, 0.045, -CABIN_DROP - 0.006, -CABIN_DROP + 0.01, ROPE); // the grip bar
  slab(b, 0, 0, 0.05, 0.045, -CABIN_DROP - 0.085, -CABIN_DROP - 0.006, colour); // the body
  slab(b, 0, 0, 0.051, 0.046, -CABIN_DROP - 0.066, -CABIN_DROP - 0.03, GLASS); // windows all round
  pyramid(b, 0, 0, 0.055, 0.05, -CABIN_DROP - 0.006, -CABIN_DROP + 0.016, ROOF); // a shallow roof
  return b.geometry();
}
