/** The ways the computer fights: what each likes to open with, by distance, and what it is better or worse at. Between them every blow of the game is given. */
import type { Step } from './combos';
import type { Style } from './own';

export const TEMPERS = ['rush', 'counter', 'grapple', 'dance', 'patient'] as const;
export type Temper = (typeof TEMPERS)[number];
/** Not blows: guard, a great move if it is paid for, a step in, a pause. */
export type Opening = Step | 'guards' | 'great' | 'walk' | 'wait';
/** How often, of what they are together; several: one after the other. */
export type Taste = readonly (readonly [often: number, opening: readonly Opening[]])[];
export interface Manner {
  readonly near: Taste;
  readonly mid: Taste;
  readonly far: Taste;
  /** In a hundred, more or less often than the level says. */
  readonly guards: number;
  readonly acts: number;
  /** Added to the hundredths of the level. */
  readonly parries: number;
}
const taste = (told: string): Taste => told.split(', ').map((row) => {
  const [often, ...names] = row.split(' ');
  return [Number(often), names as Opening[]];
});

export const MANNERS: Readonly<Record<Temper, Manner>> = {
  // Always on you: runs in, short blows, never lets go.
  rush: {
    near: taste('12 light, 12 punch, 12 elbow, 8 kick, 6 punchup, 5 kicklow, 4 low, 9 knee, 4 hook, 6 own, 8 ownf, 5 throwf, 3 takedown, 4 launcher'),
    mid: taste('14 dash headbutt, 12 dash flyknee, 8 dash slide, 14 dash ownrun, 8 jump dive, 6 jump ownair, 6 jump airpunch, 12 walk, 6 ownf'),
    far: taste('50 dash, 30 walk, 10 jump, 10 dash ownrun'),
    guards: -30, parries: 0, acts: -8,
  },
  // Lets you come, slips under, and answers.
  counter: {
    near: taste('12 weave body, 8 weave axe, 10 backfist, 12 hook, 14 guards, 6 low, 10 ownb, 6 punchlow, 6 kick, 6 light, 9 backdash lunge, 5 heavy, 5 feint'),
    mid: taste('14 backdash lunge, 18 wait, 18 walk, 8 backfist, 8 heavy, 6 kick, 6 great, 6 jump airheavy'),
    far: taste('40 walk, 30 wait, 20 dash, 10 jump'),
    guards: 14, parries: 14, acts: 0,
  },
  // Wants its hands on you: every throw, and what opens the way to them.
  grapple: {
    near: taste('4 throw, 5 throwf, 5 throwb, 5 takedown, 12 knee, 13 elbow, 10 low, 12 punch, 4 punchlow, 4 weave throwb, 6 own, 7 ownd, 7 kicklow, 5 launcher, 4 feint throw'),
    mid: taste('20 walk, 8 dash takedown, 6 dash throwf, 12 dash headbutt, 10 dash slide, 10 heavy, 8 jump airkick, 8 kick, 6 great'),
    far: taste('50 dash, 40 walk, 10 jump'),
    guards: 14, parries: 6, acts: 12,
  },
  // Never twice at the same height: legs, spins, jumps.
  dance: {
    near: taste('11 kick, 11 kicklow, 10 kickup, 6 punchlow, 6 punchup, 6 sweep, 9 own, 9 ownd, 8 ownb, 7 ownf, 6 heavy, 6 launcher, 4 hook, 4 weave axe'),
    mid: taste('14 dash ownrun, 10 jump airkick, 10 jump ownair, 8 dash slide, 8 heavy, 8 ownf, 12 walk, 6 dash flyknee, 6 jump dive, 4 great'),
    far: taste('35 dash, 25 walk, 25 jump, 15 backdash'),
    guards: -20, parries: 2, acts: -6,
  },
  // Stays where its longest blows reach, keeps its power, wastes nothing.
  patient: {
    near: taste('10 low, 10 light, 10 heavy, 9 launcher, 8 punch, 8 kick, 8 ownb, 6 sweep, 12 guards, 8 backdash lunge, 6 backfist, 6 throw, 4 punchlow, 4 feint'),
    mid: taste('12 heavy, 12 great, 14 walk, 10 wait, 8 kick, 10 jump airheavy, 6 jump airlight, 6 lunge, 5 ownf, 5 sweep'),
    far: taste('55 walk, 25 wait, 15 dash, 5 jump'),
    guards: 4, parries: 4, acts: -6,
  },
};
/** Left to itself the computer prefers what fits the character. */
export const LEANS: Readonly<Record<Style, readonly Temper[]>> = { water: ['counter', 'patient'], dance: ['dance', 'rush'] };
