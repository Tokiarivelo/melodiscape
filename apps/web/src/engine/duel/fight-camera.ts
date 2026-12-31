/**
 * The director of a duel: which shot is taken, from a `FightState` and nothing else. Entrances one after the other, the sign of an ultimate from near, a blow that weighs, the last one and the winner from
 * another side. Rules it keeps (`chibi-cinema` § 5): one side of the fight, never a cut while they fight, a shot always moves. The stage melts from one frame to the next unless `cut` changes.
 */
import type { Body, FightState, Match } from './fight';
import { TICKS } from './rules';
import type { Sheet } from './sheet';
import type { Frame } from './side-view';

export interface Shot extends Frame {
  /** How far from the picture of the fight to this one, 0-1. */
  readonly share: number;
  /** Black above and below, 0-1. */
  readonly bars: number;
  /** Leaning, degrees. */
  readonly roll: number;
  /** Two shots with another number do not melt into each other. */
  readonly cut: number;
}

const smooth = (x: number): number => {
  const k = Math.min(1, Math.max(0, x));
  return k * k * (3 - 2 * k);
};
const slow = (x: number): number => 1 - (1 - Math.min(1, Math.max(0, x))) ** 3;
const to = (from: number, end: number, share: number): number => from + (end - from) * share;
const PLAIN = { roll: 0, bars: 0, cut: 0, share: 1 } as const;

/** The second one comes in while the first still holds its pose; then both stand before the fight. */
const ENTRANCES = { before: 96, cut: 44, least: 60, both: 34, back: 46 } as const;
/** Tick at which each comes in, and ticks of the whole. */
export function entrancesOf([a, b]: Match['sheets']): { readonly second: number; readonly whole: number } {
  const second = Math.max(ENTRANCES.least, a.entrance - ENTRANCES.before);
  return { second, whole: Math.max(a.entrance, second + b.entrance) + ENTRANCES.both };
}

/** From low and far to full, going round to the side of the fight. */
function entering(f: Body, side: -1 | 1, u: number, cut: number): Shot {
  const k = 0.75 * slow(u) + 0.25 * Math.min(1, u);
  return { ...PLAIN, cut, bars: 1, x: f.x / 1000, aside: -0.08 * side, y: to(0.72, 0.6, k), wide: to(1.7, 1.0, k), tall: to(2.15, 1.5, k), round: side * to(38, 12, k), pitch: to(-7, 1, k) };
}
function entrance({ sheets }: Match, s: FightState): Shot {
  const { second, whole } = entrancesOf(sheets);
  const clock = whole - s.intro;
  // What the second one comes in with is seen first behind the first one; the cut waits for the body.
  const cut = second + ENTRANCES.cut;
  if (clock < cut) return entering(s.a, -1, clock / cut, 1);
  const back = smooth((clock - (whole - ENTRANCES.back)) / ENTRANCES.back);
  return { ...entering(s.b, 1, (clock - cut) / (whole - ENTRANCES.back - cut), 2), share: 1 - back, bars: 1 - back };
}

/** It waits a little: on line, an ultimate that was only guessed is never shown near. */
const SIGN = { after: 8, comes: 10, before: 16, leaves: 12 } as const;
function ultimate(sheet: Sheet, f: Body): Shot | null {
  if (f.act !== 'ultimate') return null;
  const first = sheet.attacks.ultimate.strikes[0]?.from ?? 0;
  const share = smooth((f.t - SIGN.after) / SIGN.comes) * smooth((first - SIGN.before + SIGN.leaves - f.t) / SIGN.leaves);
  const u = slow(f.t / Math.max(1, first));
  return share > 0 ? { ...PLAIN, share, bars: share, x: f.x / 1000, y: to(0.66, 0.7, u), wide: to(1.15, 0.8, u), tall: to(1.3, 1, u), round: -f.face * to(6, 26, u), pitch: to(-2, -8, u) } : null;
}

const LAST = { comes: 7, wide: 1.7, beside: 0.16, tall: 1.3, round: 24 } as const;
const WON = { comes: 26, seconds: 3.2 } as const;
function ending(s: FightState): Shot | null {
  const winner = [s.a, s.b].find((f) => f.act === 'victory');
  if (winner) {
    const u = slow(winner.t / TICKS / WON.seconds);
    return { ...PLAIN, bars: 1, share: 1, x: winner.x / 1000, aside: -0.24 * winner.face, y: to(0.6, 0.55, u), wide: to(1.4, 1.02, u), tall: to(1.7, 1.34, u), round: winner.face * to(34, -8, u), pitch: to(-6, 1, u) };
  }
  if (s.over === 3) return null;
  const u = s.since / 60;
  const high = Math.max(s.a.y, s.b.y) / 1000;
  return { ...PLAIN, share: smooth(s.since / LAST.comes), bars: smooth(s.since / 14), x: (s.a.x + s.b.x) / 2000 + LAST.beside * (s.over === 1 ? 1 : -1) * (s.a.x < s.b.x ? 1 : -1), y: (LAST.tall + high) / 2 - 0.08, wide: Math.abs(s.a.x - s.b.x) / 1000 + LAST.wide, tall: LAST.tall + high, round: (s.a.x < s.b.x ? 1 : -1) * LAST.round * slow(u), pitch: -4 };
}

/** A strong blow brings the picture in and makes it lean; a string brings it in little by little. */
const WEIGHT = { from: 0.45, comes: 3, loses: 20, near: 0.32, roll: 2.4 } as const;
const STRING = { from: 2, whole: 7, near: 0.24 } as const;
function blow(s: FightState): Shot | null {
  const [a, b] = [s.a, s.b];
  const struck = s.blow === 'struck' || s.blow === 'thrown';
  const power = struck ? Math.max(0, s.blowPower / 1000 - WEIGHT.from) / (1 - WEIGHT.from) : 0;
  const weight = power * smooth((s.blowAge + 1) / WEIGHT.comes) * Math.exp(-Math.max(0, s.blowAge - 8) / WEIGHT.loses);
  const string = smooth((Math.max(a.combo, b.combo) - STRING.from) / (STRING.whole - STRING.from));
  const share = WEIGHT.near * weight + STRING.near * string;
  if (share < 0.004) return null;
  const middle = (a.x + b.x) / 2000;
  const [low, high] = [Math.min(a.y, b.y) / 1000 - 0.08, Math.max(a.y, b.y) / 1000 + 1.1];
  const way = (b.combo > 0 ? 1 : -1) * (a.x < b.x ? 1 : -1);
  return { ...PLAIN, share, x: to(middle, s.blowX / 1000, 0.6), y: (low + high) / 2 + 0.04, wide: Math.abs(a.x - b.x) / 1000 + 0.95, tall: Math.max(1.16, high - low), round: 16 * way, pitch: -2, roll: WEIGHT.roll * weight * way };
}

export function shotOf(match: Match, state: FightState): Shot | null {
  if (state.intro > 0) return entrance(match, state);
  if (state.over) return ending(state);
  return ultimate(match.sheets[0], state.a) ?? ultimate(match.sheets[1], state.b) ?? blow(state);
}
