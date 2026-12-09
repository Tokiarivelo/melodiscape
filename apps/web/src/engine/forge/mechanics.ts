/**
 * Mechanics of an assembled machine (spec 18 phase 8), pure: the extras a `music-world.build.v1` object cannot say in
 * its parts — a drum whose pins play the melody on a comb, cables that grow along a path on sustained notes, and the
 * dotted guide lines of the exploded view.
 */
import type { Vec3 } from '../types';
import type { BuildPartData } from './build';
import type { ForgeAnalysis } from './types';

export interface DrumSpec {
  /** Part id of the drum (a cylinder whose axis is turned to z by `rotationX`). */
  readonly partId: string;
  /** Part ids of the comb teeth, from the lowest note (longest tooth) to the highest. */
  readonly toothIds: readonly string[];
  readonly radius: number;
  /** Turns of the drum per beat (its `spin` motion amount). */
  readonly spin: number;
  /** How far a plucked tooth springs up, metres. */
  readonly lift: number;
}

export interface CableSpec {
  readonly id: string;
  /** Stage whose span the cable grows in. */
  readonly stage: string;
  readonly points: readonly Vec3[];
  readonly radius: number;
  readonly color: string;
}

export interface MachineMechanics {
  readonly drum?: DrumSpec;
  readonly cables?: readonly CableSpec[];
}

/** A note held at least this long makes a cable grow faster. */
export const SUSTAIN_SEC = 0.6;
/** Growth weight between sustained notes, so a cable still finishes in a song without any. */
const BASE_RATE = 0.25;
const SAMPLES = 64;

export interface GrowthCurve {
  readonly start: number;
  readonly end: number;
  /** Cumulative growth at `SAMPLES + 1` evenly spaced times, 0 to 1. */
  readonly values: Float64Array;
}

export function compileGrowth(analysis: ForgeAnalysis, start: number, end: number): GrowthCurve {
  const span = Math.max(end - start, 1e-3);
  const held = analysis.notes.filter((n) => n.duration >= SUSTAIN_SEC && n.time < end && n.time + n.duration > start);
  const rate = (t: number) => BASE_RATE + (held.some((n) => t >= n.time && t < n.time + n.duration) ? 1 : 0);
  const values = new Float64Array(SAMPLES + 1);
  let sum = 0;
  for (let i = 1; i <= SAMPLES; i++) {
    sum += rate(start + ((i - 0.5) / SAMPLES) * span);
    values[i] = sum;
  }
  for (let i = 1; i <= SAMPLES; i++) values[i] = values[i]! / sum;
  return { start, end: start + span, values };
}

/** Grown share of a cable at `t`: 0 before its stage, 1 after, monotone in between. */
export function growthAt(curve: GrowthCurve, t: number): number {
  if (t <= curve.start) return 0;
  if (t >= curve.end) return 1;
  const x = ((t - curve.start) / (curve.end - curve.start)) * SAMPLES;
  const i = Math.floor(x);
  const a = curve.values[i]!;
  const b = curve.values[Math.min(i + 1, SAMPLES)]!;
  return a + (b - a) * (x - i);
}

/**
 * Dotted guide line of an exploded part: from where it is shown to its final place, while it waits or docks.
 * Null once it is in place, before it appears, or when it does not move (grows on the spot).
 */
export function guideLine(
  part: BuildPartData,
  shown: { readonly dx: number; readonly dy: number; readonly dz: number; readonly visible: boolean },
  progress: number,
): { readonly from: Vec3; readonly to: Vec3 } | null {
  if (!shown.visible || progress >= 1) return null;
  if (Math.hypot(shown.dx, shown.dy, shown.dz) < 1e-3) return null;
  const to = part.position;
  return { from: { x: to.x + shown.dx, y: to.y + shown.dy, z: to.z + shown.dz }, to };
}
