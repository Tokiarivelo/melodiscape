/** Two made-up fighters and the tools to play them, for the tests: no file, no picture. */
import { BUTTON } from './buttons';
import { begin, step, type Body, type FightState, type Match } from './fight';
import { sheetOf } from './sheet';
import type { DuelMove, FighterFacts } from './types';

const move = (name: string, kind: DuelMove['kind'], seconds: number, distance = 1, reactions: DuelMove['reactions'] = []): DuelMove => ({
  name, kind, seconds, foe: { azimuth: 0, distance }, reactions, blows: reactions.map(({ t }) => ({ t, power: 0.5 })),
});
export const FACTS: FighterFacts = {
  moves: [
    move('idle', 'idle', 4.8),
    move('entrance', 'entrance', 3.4),
    move('combo', 'attack', 2.7, 0.7, [{ t: 0.42, move: 'hit', push: 0.1 }, { t: 0.92, move: 'hit', push: 0.1 }, { t: 1.62, move: 'down', push: 0.4 }]),
    move('power_1', 'power', 3, 1.1, [{ t: 0.72, move: 'hit', push: 0.1 }, { t: 1.4, move: 'down', push: 0.5 }]),
    move('power_2', 'power', 3, 1.05, [{ t: 0.6, move: 'hit', push: 0.1 }, { t: 1.31, move: 'down', push: 0.5 }]),
    move('ultimate', 'ultimate', 5.4, 0.9, [{ t: 1.98, move: 'hit', push: 0 }, { t: 3.02, move: 'hit', push: 0 }, { t: 4.5, move: 'down', push: 0.8 }]),
    move('hit', 'hit', 1),
    move('down', 'down', 2.6),
    move('victory', 'victory', 3),
  ],
};
const SHEET = sheetOf(FACTS);
export const MATCH: Match = { sheets: [SHEET, SHEET], length: 60 * 180, intro: 0 };

/** `[buttons, ticks]` of each side, one after the other; a side that has nothing left lets go. */
export type Script = readonly (readonly [buttons: number, ticks: number])[];
export function at(script: Script, tick: number): number {
  let left = tick;
  for (const [buttons, ticks] of script) {
    if (left < ticks) return buttons;
    left -= ticks;
  }
  return 0;
}
/** Plays both scripts; every state on the way. */
export function play(a: Script, b: Script, ticks: number, from: Partial<Record<'a' | 'b', Partial<Body>>> = {}, match: Match = MATCH): FightState[] {
  const first = begin(match);
  Object.assign(first.a, from.a);
  Object.assign(first.b, from.b);
  const states = [first];
  for (let i = 0; i < ticks; i++) states.push(step(match, states[i]!, [at(a, i), at(b, i)]));
  return states;
}
/** Near enough for every blow. */
export const NEAR = { a: { x: -300 }, b: { x: 300 } } as const;
export const press = (buttons: number, after = 60): Script => [[buttons, 2], [0, after]];

/** Whole numbers from a seed, 0 to `below`. */
export function dice(seed: number): (below: number) => number {
  let x = seed | 0 || 1;
  return (below) => {
    x ^= x << 13;
    x ^= x >>> 17;
    x ^= x << 5;
    return (x >>> 0) % below;
  };
}
/** Buttons as a player who presses everything would. */
export function hands(seed: number): () => number {
  const roll = dice(seed);
  let now = 0;
  return () => {
    if (roll(6) === 0) now = roll(2048);
    if (roll(9) === 0) now = Object.values(BUTTON)[roll(11)]!;
    return now;
  };
}
export const mirrored = (buttons: number): number => (buttons & ~3) | (buttons & 1 ? 2 : 0) | (buttons & 2 ? 1 : 0);
