/**
 * Run stage of a machine (spec 18 task 4.1), pure: once a part is in place its motion follows the beat grid — gears
 * spin, pistons pump on every beat, arms swing once a bar, lamps blink on the beats.
 */
import type { Build } from '@/templates/generated';
import { lastAtOrBefore } from './state';

export type PartMotion = NonNullable<Build['parts'][number]['motion']>;

export interface MotionOffset {
  readonly dx: number;
  readonly dy: number;
  readonly dz: number;
  readonly rx: number;
  readonly ry: number;
  readonly rz: number;
  readonly visible: boolean;
}

const BEATS_PER_BAR = 4;

/** Beats elapsed at `t` as a continuous number (k + share of the current beat). */
export function beatPhase(beats: readonly number[], t: number): number {
  const k = lastAtOrBefore(beats, t);
  if (k < 0) return 0;
  const next = beats[k + 1] ?? beats[k]! + (k > 0 ? beats[k]! - beats[k - 1]! : 0.5);
  return k + Math.min((t - beats[k]!) / Math.max(next - beats[k]!, 1e-3), 1);
}

/** Motion of a part at `t`; nothing until it is fully in place (`progress` 1). */
export function motionAt(motion: PartMotion, beats: readonly number[], t: number, progress: number): MotionOffset {
  const still: MotionOffset = { dx: 0, dy: 0, dz: 0, rx: 0, ry: 0, rz: 0, visible: true };
  if (progress < 1) return still;
  const phase = beatPhase(beats, t);
  const axis = motion.axis;
  const along = (v: number) => ({ dx: axis === 'x' ? v : 0, dy: axis === 'y' ? v : 0, dz: axis === 'z' ? v : 0 });
  const turn = (v: number) => ({ rx: axis === 'x' ? v : 0, ry: axis === 'y' ? v : 0, rz: axis === 'z' ? v : 0 });
  switch (motion.kind) {
    case 'spin':
      return { ...still, ...turn(phase * motion.amount * Math.PI * 2) };
    case 'piston':
      return { ...still, ...along((1 - Math.abs(Math.cos(phase * Math.PI))) * motion.amount) };
    case 'swing':
      return { ...still, ...turn(Math.sin((phase / BEATS_PER_BAR) * Math.PI * 2) * motion.amount) };
    case 'blink':
      return { ...still, visible: phase % 1 < 0.5 };
  }
}
