/**
 * The camera of a making, pure: it never stops turning round the work, and it cuts on the beats from the whole stage to the hand's breadth where the
 * work is being done. Lengths are in heights of the thing made, angles in degrees.
 */
import type { MakingPlan } from './plan';

export interface MakingView {
  /** Added to the slow turn round the work. */
  readonly az: number;
  readonly el: number;
  readonly away: number;
  readonly fov: number;
  /** Height looked at. */
  readonly look: number;
  /** 0 looks at the middle of the thing, 1 at the place being worked on. */
  readonly work: number;
  readonly roll: number;
}

export interface MakingShot {
  readonly name: ShotName;
  readonly from: number;
  readonly to: number;
  readonly a: MakingView;
  readonly b: MakingView;
}

const view = (el: number, away: number, look: number, more: Partial<MakingView> = {}): MakingView => ({ az: 0, el, away, fov: 30, look, work: 0, roll: 0, ...more });

/** What each shot does from its first picture to its last. */
export const SHOTS = {
  /** Far and low, the whole stage and its wheels. */
  stage: [view(3, 4.6, 0.52, { fov: 34 }), view(12, 3.3, 0.5, { fov: 31 })],
  /** A hand's breadth from the work. */
  close: [view(10, 1.5, 0.5, { work: 0.85, fov: 27 }), view(3, 1.12, 0.5, { work: 0.9, fov: 25, az: 22 })],
  /** From the floor up and over. */
  crane: [view(2, 3.1, 0.35), view(48, 2.7, 0.5, { fov: 32 })],
  /** Between the wheels, on the floor. */
  wheels: [view(5, 2.05, 0.1, { fov: 42, az: -24 }), view(9, 1.75, 0.32, { fov: 40, az: 10, roll: -2 })],
  /** From above, as one looks at a clock. */
  dial: [view(74, 4.0, 0.2, { fov: 33 }), view(50, 3.3, 0.4, { fov: 31, az: 18 })],
  /** From under, the thing grows against the wheels behind. */
  hero: [view(-3, 2.3, 0.6, { fov: 42, roll: 2 }), view(2, 2.7, 0.55, { fov: 36 })],
  /** Level, half the thing in the picture, along it. */
  along: [view(6, 1.9, 0.25, { work: 0.45 }), view(8, 1.7, 0.75, { work: 0.45, az: 30 })],
  /** Back from the face to all of it. */
  reveal: [view(2, 1.25, 0.72, { fov: 27 }), view(5, 3.4, 0.5, { fov: 31 })],
} as const satisfies Readonly<Record<string, readonly [MakingView, MakingView]>>;
export type ShotName = keyof typeof SHOTS;

/** The order the shots come in; the first of a chapter shows where we are. */
const OPENINGS: readonly ShotName[] = ['stage', 'crane', 'hero', 'along', 'wheels', 'stage'];
const REELS: readonly ShotName[] = ['close', 'along', 'hero', 'close', 'wheels', 'crane', 'close', 'dial'];
/** Seconds a shot may last; it ends on a beat. */
export const SHOT_S = { least: 3.2, most: 6.5 } as const;
/** Degrees a second the camera goes round. */
export const TURN = 13;

const smooth = (x: number): number => {
  const k = Math.min(1, Math.max(0, x));
  return k * k * (3 - 2 * k);
};
const lerp = (a: number, b: number, k: number): number => a + (b - a) * k;

/** The shots of the making, end to end, cut on beats and on the chapters. */
export function makingShots(plan: MakingPlan): MakingShot[] {
  const shots: MakingShot[] = [];
  let reel = 0;
  plan.stages.forEach((stage, i) => {
    const long = stage.end - stage.start;
    const last = i === plan.stages.length - 1;
    const n = Math.max(1, Math.round(long / ((SHOT_S.least + SHOT_S.most) / 2)));
    let from = stage.start;
    for (let k = 0; k < n; k++) {
      const ideal = stage.start + ((k + 1) * long) / n;
      const to = k === n - 1 ? stage.end : nearestBeat(plan.beats, ideal, from + 1, stage.end - 1);
      const name: ShotName = last && k === n - 1 ? 'reveal' : k === 0 ? OPENINGS[i % OPENINGS.length]! : REELS[reel++ % REELS.length]!;
      const [a, b] = SHOTS[name];
      // Every other shot is played backwards: in, then out, then in.
      const back = shots.length % 2 === 1 && name !== 'reveal' && name !== 'stage' && name !== 'hero';
      shots.push({ name, from, to, a: back ? b : a, b: back ? a : b });
      from = to;
    }
  });
  return shots;
}

function nearestBeat(beats: readonly number[], ideal: number, lo: number, hi: number): number {
  let best = ideal;
  let gap = 0.8;
  for (const b of beats) {
    if (b > lo && b < hi && Math.abs(b - ideal) < gap) {
      gap = Math.abs(b - ideal);
      best = b;
    }
  }
  return best;
}

/** Where the camera is at `t`: `az` holds the turn. A little life in it, never a tremble. */
export function makingViewAt(shots: readonly MakingShot[], t: number): MakingView & { readonly shot: number } {
  const n = shots.findIndex((s) => t < s.to);
  const shot = n < 0 ? shots.length - 1 : n;
  const { from, to, a, b } = shots[shot]!;
  const k = smooth((t - from) / Math.max(1e-6, to - from));
  const sway = 0.7;
  return {
    shot,
    az: lerp(a.az, b.az, k) + TURN * t + sway * Math.sin(t * 0.83),
    el: lerp(a.el, b.el, k) + sway * 0.6 * Math.sin(t * 0.61 + 1.7),
    away: lerp(a.away, b.away, k),
    fov: lerp(a.fov, b.fov, k),
    look: lerp(a.look, b.look, k),
    work: lerp(a.work, b.work, k),
    roll: lerp(a.roll, b.roll, k),
  };
}
