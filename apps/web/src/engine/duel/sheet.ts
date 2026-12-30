/**
 * The blows of a fighter as data: when they hurt, how far, how much. The short ones are the same for everybody; the string, the powers and the ultimate are read from the marks of the
 * fighter's own clips, so a new character brings its own fight with its file. Whole numbers only.
 */
import { TICKS } from './rules';
import type { DuelMove, FighterFacts } from './types';

/** `over`: from the air, crouching guard does not stop it. `throw`: no guard stops it, crouching avoids it. */
export type Height = 'high' | 'mid' | 'low' | 'over' | 'throw' | 'burst';

export interface Strike {
  /** Ticks of the blow when it hurts. */
  readonly from: number;
  readonly to: number;
  readonly height: Height;
  readonly damage: number;
  /** Ticks the other one is held, struck and in guard. */
  readonly stun: number;
  readonly guard: number;
  readonly push: number;
  readonly reach: number;
  /** Highest place of feet it touches. */
  readonly tall: number;
  /** Speed upwards it gives; 0: the other one stays on the ground. */
  readonly lift: number;
  /** What it takes from the guard gauge, and points in the air. */
  readonly cost: number;
  readonly juggle: number;
  /** 0-1000: hit stop, shake, sparks. */
  readonly power: number;
}
/** From these ticks on, a blow that touched may become one of these. */
export interface Cancel {
  readonly from: number;
  readonly to: number;
  readonly into: readonly AttackName[];
  /** Also when it touched nothing. */
  readonly always?: boolean;
}
export type AttackName =
  | 'light' | 'light2' | 'light3' | 'heavy' | 'launcher' | 'low' | 'sweep' | 'airlight' | 'airheavy' | 'throw' | 'throwing' | 'power1' | 'power2' | 'strike' | 'ultimate' | 'burst';
export interface Attack {
  readonly name: AttackName;
  readonly length: number;
  readonly strikes: readonly Strike[];
  /** It goes forward by so much a tick. */
  readonly slides: readonly { readonly from: number; readonly to: number; readonly by: number }[];
  readonly cancel: Cancel | null;
  /** Bars of power, in thousandths. */
  readonly cost: number;
  /** Down on one knee: what is high passes over. */
  readonly crouched: boolean;
  /** What is shown: a clip, and which second of it at which tick. */
  readonly clip: string;
  readonly keys: readonly (readonly [tick: number, seconds: number])[];
}
export interface Sheet {
  readonly attacks: Readonly<Record<AttackName, Attack>>;
  /** Ticks of the clips that are played whole. */
  readonly entrance: number;
  readonly victory: number;
  readonly idle: number;
  /** Seconds of every clip of the file. */
  readonly clips: Readonly<Record<string, number>>;
}

const STRIKE: Strike = { from: 0, to: 0, height: 'high', damage: 0, stun: 18, guard: 12, push: 20, reach: 900, tall: 420, lift: 0, cost: 60, juggle: 1, power: 300 };
const strike = (from: number, to: number, more: Partial<Strike>): Strike => ({ ...STRIKE, from, to, ...more });
const NONE = { slides: [], cancel: null, cost: 0, crouched: false } as const;
const SPECIAL = ['power1', 'power2', 'strike'] as const;
/** Clip shown at the pace of the blow: its sign on the sign, its recovery on the recovery. */
const fit = (seconds: number, sign: number, hurts: number, from: number, to: number, length: number): Attack['keys'] => [[0, 0], [from, sign], [to, hurts], [length, seconds]];

interface Short {
  readonly clip: string;
  readonly from: number;
  readonly to: number;
  readonly length: number;
  readonly strike: Partial<Strike>;
  readonly more?: Partial<Attack>;
}
/** The blows everybody has: sign, end of the blow, end. The clips are in `moves.glb`, written once for the shared skeleton. */
const SHORT: Readonly<Partial<Record<AttackName, Short>>> = {
  heavy: { clip: 'heavy', from: 15, to: 18, length: 40, strike: { height: 'mid', damage: 85, stun: 22, guard: 15, push: 42, reach: 1000, cost: 130, juggle: 2, power: 600 }, more: { slides: [{ from: 8, to: 15, by: 16 }], cancel: { from: 15, to: 26, into: SPECIAL } } },
  launcher: { clip: 'launcher', from: 14, to: 17, length: 46, strike: { height: 'mid', damage: 70, guard: 13, push: 6, reach: 860, tall: 700, lift: 74, cost: 120, juggle: 2, power: 700 }, more: { cancel: { from: 14, to: 28, into: SPECIAL } } },
  low: { clip: 'low', from: 9, to: 11, length: 25, strike: { height: 'low', damage: 32, stun: 15, guard: 10, push: 18, reach: 880, tall: 120, cost: 40, power: 200 }, more: { crouched: true, cancel: { from: 9, to: 18, into: ['low', 'sweep', ...SPECIAL] } } },
  sweep: { clip: 'sweep', from: 17, to: 20, length: 48, strike: { height: 'low', damage: 65, guard: 12, push: 14, reach: 1000, tall: 160, lift: 34, cost: 90, juggle: 3, power: 500 }, more: { crouched: true } },
  airlight: { clip: 'airlight', from: 7, to: 15, length: 30, strike: { height: 'over', damage: 45, stun: 18, guard: 12, push: 18, reach: 800, tall: 1200, cost: 60, power: 300 } },
  airheavy: { clip: 'airheavy', from: 11, to: 18, length: 40, strike: { height: 'over', damage: 75, stun: 23, guard: 16, push: 30, reach: 860, tall: 1300, cost: 110, juggle: 2, power: 550 } },
  throw: { clip: 'throw', from: 9, to: 11, length: 36, strike: { height: 'throw', reach: 660, tall: 0, power: 0 } },
  strike: { clip: 'strike', from: 11, to: 15, length: 58, strike: { height: 'mid', damage: 40, guard: 18, push: 60, reach: 1150, cost: 250, power: 800 }, more: { slides: [{ from: 4, to: 14, by: 62 }], cost: 3000 } },
};
/** In a throw: when the other one is let go, and what it costs. */
const THROW = { lets: 34, length: 52, damage: 130, push: 46, lift: 48 } as const;
/** Signs of the powers are shown faster than in the gallery, and never longer than this. */
const POWER = { sign: 22, hurry: 1.6, rest: 30, damage: 190, reach: 480, end: 12 } as const;
const ULTIMATE = { damage: 430, hurry: 1.25, rest: 36 } as const;
const STRING = { sign: 9, gap: 8, rest: 20, damage: [38, 42, 74], stun: [21, 27, 0], push: [16, 18, 40] } as const;

const tick = (seconds: number): number => Math.round(seconds * TICKS);
const find = (facts: FighterFacts, name: string): DuelMove | undefined => facts.moves.find((m) => m.name === name);

/** The three blows of the fighter's `combo`, each its own move: pressing again, or holding, goes on. */
function stringOf(facts: FighterFacts): Pick<Sheet['attacks'], 'light' | 'light2' | 'light3'> {
  const clip = find(facts, 'combo');
  const blows = clip?.reactions.length ? [...clip.reactions].sort((a, b) => a.t - b.t).slice(0, 3) : [];
  const times = [0, 1, 2].map((i) => blows[i]?.t ?? 0.4 + 0.5 * i);
  const reach = Math.round((clip?.foe.distance ?? 0.7) * 1000) + 230;
  const names = ['light', 'light2', 'light3'] as const;
  const made = names.map((name, i): Attack => {
    const last = i === 2;
    const at = times[i]!;
    // The clip goes on from where the blow before was given.
    const begins = i === 0 ? Math.max(0, at - (STRING.sign * 1.6) / TICKS) : times[i - 1]! + 4 / TICKS;
    const sign = i === 0 ? STRING.sign : last ? 16 : 12;
    const length = sign + (last ? 30 : STRING.rest);
    const ends = Math.min(clip?.seconds ?? 2, last ? at + 0.8 : at + STRING.rest / TICKS);
    return {
      ...NONE,
      name,
      length,
      strikes: [strike(sign, sign + 2, { height: last ? 'mid' : 'high', damage: STRING.damage[i]!, stun: STRING.stun[i]!, guard: last ? 16 : 12, push: STRING.push[i]!, reach, lift: last ? 40 : 0, cost: last ? 110 : 45, juggle: last ? 3 : 1, power: last ? 700 : 300, tall: 560 })],
      slides: [{ from: 2, to: sign, by: last ? 14 : 8 }],
      cancel: { from: sign + 2, to: sign + 2 + STRING.gap + 6, into: last ? SPECIAL : [names[i + 1]!, 'heavy', 'launcher', 'low', 'sweep', ...SPECIAL] },
      clip: 'combo',
      keys: [[0, begins], [sign, at], [length, ends]],
    };
  });
  return { light: made[0]!, light2: made[1]!, light3: made[2]! };
}

/** A power or an ultimate: every reaction its clip gives to the other one is a blow; the last one throws. */
function greatOf(facts: FighterFacts, from: string, name: 'power1' | 'power2' | 'ultimate'): Attack {
  const clip = find(facts, from);
  const great = name === 'ultimate';
  const { damage, hurry, rest } = great ? ULTIMATE : POWER;
  const reactions = clip?.reactions.length ? [...clip.reactions].sort((a, b) => a.t - b.t) : [{ t: 0.6, move: 'down' as const, push: 0.5 }];
  const first = reactions[0]!.t;
  // Only what the sign cannot say in its time is left out, from its start.
  const sign = great ? tick(first / hurry) : Math.min(POWER.sign, tick(first / hurry));
  const begins = great ? 0 : Math.max(0, first - (sign * 2) / TICKS);
  const ticks = reactions.map((r) => sign + tick((r.t - first) / hurry));
  const last = ticks.at(-1)!;
  const each = Math.trunc(damage / (reactions.length + 1));
  const reach = Math.round((clip?.foe.distance ?? 1) * 1000) + POWER.reach;
  const length = last + rest;
  const seconds = clip?.seconds ?? 2;
  return {
    ...NONE,
    name,
    length,
    strikes: ticks.map((t, i) => {
      const ends = i === ticks.length - 1;
      return strike(t, t + 3, { height: 'mid', damage: ends ? each * 2 : each, stun: Math.max(24, ((ticks[i + 1] ?? t) - t) + 12), guard: 18, push: ends ? 56 : 4, reach, tall: 1100, lift: ends ? 52 : 0, cost: ends ? 160 : 70, juggle: ends ? 3 : 0, power: ends ? 900 : 450 });
    }),
    cost: great ? 0 : 1000,
    clip: from,
    keys: [[0, begins], ...ticks.map((t, i) => [t, reactions[i]!.t] as const), [length, Math.min(seconds, reactions.at(-1)!.t + (rest / TICKS) * hurry)]],
  };
}

export function sheetOf(facts: FighterFacts): Sheet {
  const clips = Object.fromEntries(facts.moves.map((m) => [m.name, m.seconds]));
  const short = Object.fromEntries(
    Object.entries(SHORT).map(([name, { clip, from, to, length, strike: told, more }]) => {
      const known = find(facts, clip);
      const [sign, hurts] = [known?.blows[0]?.t ?? from / TICKS, (known?.blows[0]?.t ?? from / TICKS) + (to - from) / TICKS];
      return [name, { ...NONE, name, length, strikes: [strike(from, to, told)], clip, keys: fit(known?.seconds ?? length / TICKS, sign, hurts, from, to, length), ...more }];
    }),
  ) as unknown as Sheet['attacks'];
  const throwing = find(facts, 'throwing');
  return {
    attacks: {
      ...short,
      ...stringOf(facts),
      power1: greatOf(facts, 'power_1', 'power1'),
      power2: greatOf(facts, 'power_2', 'power2'),
      ultimate: greatOf(facts, 'ultimate', 'ultimate'),
      throwing: { ...NONE, name: 'throwing', length: THROW.length, strikes: [strike(THROW.lets, THROW.lets, { height: 'throw', damage: THROW.damage, push: THROW.push, lift: THROW.lift, juggle: 3, power: 700 })], clip: 'throwing', keys: fit(throwing?.seconds ?? THROW.length / TICKS, throwing?.blows[0]?.t ?? THROW.lets / TICKS, (throwing?.blows[0]?.t ?? THROW.lets / TICKS) + 0.05, THROW.lets, THROW.lets + 3, THROW.length) },
      burst: { ...NONE, name: 'burst', length: 34, strikes: [strike(8, 12, { height: 'burst', push: 70, lift: 40, reach: 1150, tall: 1500, cost: 0, juggle: 0, power: 800 })], clip: 'burst', keys: fit(clips['burst'] ?? 34 / TICKS, 8 / TICKS, 12 / TICKS, 8, 12, 34) },
    },
    entrance: tick(clips['entrance'] ?? 0),
    victory: tick(clips['victory'] ?? 0),
    idle: Math.max(1, tick(clips['idle'] ?? 1)),
    clips,
  };
}
