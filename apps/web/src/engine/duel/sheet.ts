/**
 * The blows of a fighter as data: when they hurt, how far, how much. The short ones are the same for everybody; the string, the powers and the ultimate are read from the marks of the
 * fighter's own clips, so a new character brings its own fight with its file. Whole numbers only.
 */
import { CHAIN_OF, fit, NONE, SPECIAL, strike, STRING_OF, type Attack, type AttackName, type CommonName, type OwnName, type Strike } from './blow';
import { ownOf, styleOf, type Style } from './own';
import { TICKS } from './rules';
import type { DuelMove, FighterFacts } from './types';

export type { Attack, AttackName, Strike } from './blow';

export interface Sheet {
  readonly attacks: Readonly<Record<CommonName, Attack> & Partial<Record<OwnName, Attack>>>;
  /** Null: only what everybody has. */
  readonly style: Style | null;
  /** Ticks of the clips that are played whole. */
  readonly entrance: number;
  readonly victory: number;
  readonly idle: number;
  /** Seconds of every clip of the file. */
  readonly clips: Readonly<Record<string, number>>;
}

interface Short {
  readonly clip: string;
  readonly from: number;
  readonly to: number;
  readonly length: number;
  readonly strike: Partial<Strike>;
  readonly more?: Partial<Attack>;
}
/** Goes on with any other punch or kick; steps in a little, so that a long chain is not pushed out of reach. */
const chained = (from: number, to: number, by: number): Partial<Attack> => ({ slides: [{ from: 2, to: from, by }], cancel: { from, to: to + 10, into: CHAIN_OF, missed: 6 } });
/** The blows everybody has: sign, end of the blow, end. The clips are in `moves.glb`, written once for the shared skeleton. */
const SHORT: Readonly<Partial<Record<AttackName, Short>>> = {
  heavy: { clip: 'heavy', from: 15, to: 18, length: 40, strike: { height: 'mid', damage: 85, stun: 22, guard: 15, push: 42, reach: 1000, cost: 130, juggle: 2, power: 600, mark: 'belly' }, more: { feint: 7, slides: [{ from: 8, to: 15, by: 16 }], cancel: { from: 15, to: 26, into: ['axe', 'ownf', ...SPECIAL] } } },
  launcher: { clip: 'launcher', from: 14, to: 17, length: 46, strike: { height: 'mid', damage: 70, guard: 13, push: 6, reach: 860, tall: 700, lift: 74, cost: 120, juggle: 2, power: 700 }, more: { jumps: true, cancel: { from: 14, to: 28, into: SPECIAL } } },
  low: { clip: 'low', from: 9, to: 11, length: 25, strike: { height: 'low', damage: 32, stun: 21, guard: 10, push: 14, reach: 880, tall: 120, cost: 40, power: 200, mark: 'legs' }, more: { crouched: true, cancel: { from: 9, to: 18, into: ['low', 'sweep', ...CHAIN_OF] } } },
  sweep: { clip: 'sweep', from: 17, to: 20, length: 48, strike: { height: 'low', damage: 65, guard: 12, push: 14, reach: 1000, tall: 160, lift: 34, cost: 90, juggle: 3, power: 500, mark: 'legs' }, more: { crouched: true } },
  airlight: { clip: 'airlight', from: 7, to: 15, length: 30, strike: { height: 'over', damage: 45, stun: 18, guard: 12, push: 18, reach: 800, tall: 1200, cost: 60, power: 300 }, more: { cancel: { from: 7, to: 22, into: ['airpunch', 'airkick', 'airheavy', 'dive', 'airthrow', 'ownair'] } } },
  airheavy: { clip: 'airheavy', from: 11, to: 18, length: 40, strike: { height: 'over', damage: 75, stun: 23, guard: 16, push: 30, reach: 860, tall: 1300, cost: 110, juggle: 2, power: 550, mark: 'slam' } },
  throw: { clip: 'throw', from: 9, to: 11, length: 36, strike: { height: 'throw', reach: 660, tall: 0, power: 0 }, more: { gives: 'throwing' } },
  // Punches and kicks: low, level, high; two of each, the second one when the same is asked again in a chain.
  punch: { clip: 'jab', from: 8, to: 10, length: 28, strike: { height: 'mid', damage: 30, stun: 22, guard: 12, push: 12, reach: 820, cost: 40, power: 250 }, more: chained(8, 10, 10) },
  punch2: { clip: 'hook', from: 11, to: 13, length: 33, strike: { height: 'mid', damage: 36, stun: 24, guard: 13, push: 14, reach: 860, cost: 50, power: 350 }, more: chained(11, 13, 12) },
  punchup: { clip: 'uppercut', from: 10, to: 12, length: 34, strike: { damage: 38, stun: 24, guard: 13, push: 10, reach: 780, tall: 800, cost: 60, power: 400 }, more: chained(10, 12, 10) },
  punchup2: { clip: 'launcher', from: 13, to: 16, length: 46, strike: { height: 'mid', damage: 52, guard: 13, push: 6, reach: 840, tall: 800, lift: 66, cost: 90, juggle: 2, power: 650 }, more: { ...chained(13, 16, 12), jumps: true } },
  punchlow: { clip: 'lowpunch', from: 9, to: 11, length: 31, strike: { height: 'low', damage: 28, stun: 23, guard: 11, push: 10, reach: 800, tall: 160, cost: 40, power: 250, mark: 'belly' }, more: { ...chained(9, 11, 10), crouched: true } },
  punchlow2: { clip: 'body', from: 10, to: 12, length: 33, strike: { height: 'mid', damage: 38, stun: 25, guard: 13, push: 12, reach: 800, cost: 60, power: 400, mark: 'belly' }, more: chained(10, 12, 12) },
  kick: { clip: 'midkick', from: 12, to: 14, length: 36, strike: { height: 'mid', damage: 42, stun: 25, guard: 14, push: 18, reach: 960, cost: 60, power: 450, mark: 'belly' }, more: chained(12, 14, 12) },
  kick2: { clip: 'heavy', from: 14, to: 17, length: 39, strike: { height: 'mid', damage: 50, stun: 26, guard: 14, push: 24, reach: 1000, cost: 80, juggle: 2, power: 550, mark: 'belly' }, more: chained(14, 17, 14) },
  kickup: { clip: 'highkick', from: 14, to: 17, length: 42, strike: { damage: 52, stun: 27, guard: 15, push: 18, reach: 960, tall: 800, cost: 80, power: 550, mark: 'spin' }, more: chained(14, 17, 12) },
  kickup2: { clip: 'axe', from: 16, to: 19, length: 48, strike: { height: 'over', damage: 60, guard: 16, push: 14, reach: 900, tall: 800, lift: 20, cost: 110, juggle: 3, power: 650, mark: 'slam' }, more: chained(16, 19, 18) },
  kicklow: { clip: 'shinkick', from: 10, to: 12, length: 32, strike: { height: 'low', damage: 32, stun: 23, guard: 11, push: 12, reach: 900, tall: 140, cost: 50, power: 300, mark: 'legs' }, more: chained(10, 12, 12) },
  kicklow2: { clip: 'sweep', from: 16, to: 19, length: 48, strike: { height: 'low', damage: 46, guard: 12, push: 14, reach: 980, tall: 160, lift: 32, cost: 80, juggle: 3, power: 500, mark: 'legs' }, more: { ...chained(16, 19, 12), crouched: true } },
  airpunch: { clip: 'airheavy', from: 8, to: 14, length: 32, strike: { height: 'over', damage: 40, stun: 20, guard: 12, push: 14, reach: 820, tall: 1300, cost: 60, power: 400 }, more: { cancel: { from: 8, to: 22, into: ['airkick', 'airheavy', 'dive', 'airthrow', 'ownair'], missed: 6 } } },
  airkick: { clip: 'airlight', from: 8, to: 15, length: 32, strike: { height: 'over', damage: 42, stun: 20, guard: 12, push: 16, reach: 840, tall: 1300, cost: 60, power: 400, mark: 'belly' }, more: { cancel: { from: 8, to: 22, into: ['airpunch', 'airheavy', 'dive', 'airthrow', 'ownair'], missed: 6 } } },
  // Moving forward, moving back, from guard.
  elbow: { clip: 'elbow', from: 10, to: 12, length: 30, strike: { height: 'mid', damage: 46, stun: 22, guard: 13, push: 14, reach: 700, cost: 60, power: 350, mark: 'belly' }, more: { slides: [{ from: 2, to: 10, by: 22 }], cancel: { from: 12, to: 22, into: ['light2', ...STRING_OF] } } },
  hook: { clip: 'hook', from: 11, to: 13, length: 35, strike: { damage: 52, stun: 24, guard: 12, push: 30, reach: 860, cost: 60, power: 400 }, more: { slides: [{ from: 2, to: 10, by: -16 }], cancel: { from: 13, to: 22, into: ['light2', ...CHAIN_OF] } } },
  backfist: { clip: 'backfist', from: 19, to: 22, length: 47, strike: { damage: 94, stun: 31, guard: 17, push: 36, reach: 1080, cost: 140, juggle: 2, power: 700, mark: 'spin' }, more: { feint: 9, slides: [{ from: 2, to: 8, by: -14 }, { from: 10, to: 19, by: 24 }], cancel: { from: 19, to: 28, into: SPECIAL } } },
  knee: { clip: 'knee', from: 12, to: 14, length: 36, strike: { height: 'mid', damage: 66, stun: 26, guard: 17, push: 24, reach: 680, cost: 170, juggle: 2, power: 550, mark: 'belly' }, more: { slides: [{ from: 4, to: 12, by: 14 }], cancel: { from: 12, to: 22, into: ['launcher', ...CHAIN_OF] } } },
  // After another one.
  body: { clip: 'body', from: 9, to: 11, length: 30, strike: { height: 'mid', damage: 58, stun: 29, guard: 14, push: 8, reach: 760, cost: 90, power: 450, mark: 'belly' }, more: { slides: [{ from: 1, to: 9, by: 16 }], cancel: { from: 11, to: 22, into: STRING_OF } } },
  axe: { clip: 'axe', from: 17, to: 20, length: 48, strike: { height: 'over', damage: 82, guard: 18, push: 16, reach: 900, tall: 700, lift: 20, cost: 120, juggle: 3, power: 650, mark: 'slam' }, more: { slides: [{ from: 6, to: 17, by: 20 }] } },
  // From a dash, from a hop back.
  headbutt: { clip: 'headbutt', from: 9, to: 12, length: 37, strike: { height: 'mid', damage: 56, stun: 25, guard: 14, push: 26, reach: 720, cost: 80, power: 500 }, more: { slides: [{ from: 1, to: 9, by: 40 }], cancel: { from: 12, to: 24, into: ['light2', ...CHAIN_OF] } } },
  flyknee: { clip: 'flyknee', from: 14, to: 18, length: 48, strike: { height: 'mid', damage: 78, guard: 16, push: 30, reach: 760, tall: 700, lift: 40, cost: 120, juggle: 2, power: 650, mark: 'belly' }, more: { over: [4, 20], slides: [{ from: 2, to: 15, by: 38 }] } },
  slide: { clip: 'slide', from: 12, to: 18, length: 46, strike: { height: 'low', damage: 54, guard: 10, push: 10, reach: 820, tall: 120, lift: 26, cost: 60, juggle: 3, power: 400, mark: 'legs' }, more: { under: [3, 22], slides: [{ from: 2, to: 17, by: 42 }] } },
  lunge: { clip: 'lunge', from: 14, to: 17, length: 46, strike: { height: 'mid', damage: 76, stun: 24, guard: 15, push: 44, reach: 1120, cost: 110, juggle: 2, power: 600 }, more: { slides: [{ from: 3, to: 14, by: 36 }], cancel: { from: 14, to: 24, into: SPECIAL } } },
  // From the floor.
  risekick: { clip: 'risekick', from: 14, to: 17, length: 46, strike: { height: 'mid', damage: 54, guard: 12, push: 46, reach: 900, lift: 30, cost: 60, juggle: 3, power: 500, mark: 'spin' }, more: { safe: 14 } },
  riselow: { clip: 'riselow', from: 11, to: 13, length: 40, strike: { height: 'low', damage: 34, stun: 20, guard: 9, push: 28, reach: 880, tall: 120, cost: 40, power: 250, mark: 'legs' }, more: { crouched: true, safe: 9 } },
  // After a parry.
  riposte: { clip: 'riposte', from: 6, to: 8, length: 29, strike: { height: 'mid', damage: 60, stun: 25, guard: 12, push: 18, reach: 1000, cost: 60, power: 450 }, more: { slides: [{ from: 1, to: 6, by: 44 }], cancel: { from: 8, to: 20, into: ['light2', ...STRING_OF] } } },
  answer: { clip: 'answer', from: 12, to: 15, length: 46, strike: { height: 'mid', damage: 84, guard: 13, push: 6, reach: 880, tall: 700, lift: 70, cost: 120, juggle: 2, power: 750, mark: 'spin' }, more: { jumps: true, slides: [{ from: 2, to: 12, by: 22 }], cancel: { from: 12, to: 28, into: SPECIAL } } },
  // From the air.
  dive: { clip: 'dive', from: 8, to: 24, length: 40, strike: { height: 'over', damage: 68, stun: 22, guard: 13, push: 22, reach: 720, tall: 1300, cost: 100, juggle: 2, power: 550, mark: 'slam' }, more: { leap: { at: 7, along: 34, up: -44 } } },
  throwf: { clip: 'throw', from: 10, to: 12, length: 38, strike: { height: 'throw', reach: 660, tall: 0, power: 0 }, more: { gives: 'throwingf' } },
  throwb: { clip: 'throw', from: 10, to: 12, length: 38, strike: { height: 'throw', reach: 660, tall: 0, power: 0 }, more: { gives: 'throwingb' } },
  takedown: { clip: 'takedown', from: 16, to: 19, length: 50, strike: { height: 'grab', reach: 680, tall: 0, power: 0 }, more: { gives: 'takingdown', under: [6, 24], slides: [{ from: 5, to: 16, by: 26 }] } },
  airthrow: { clip: 'airthrow', from: 5, to: 9, length: 34, strike: { height: 'air', reach: 700, tall: 500, power: 0 }, more: { gives: 'airthrowing' } },
  strike: { clip: 'strike', from: 11, to: 15, length: 58, strike: { height: 'mid', damage: 40, guard: 18, push: 60, reach: 1150, cost: 250, power: 800 }, more: { slides: [{ from: 4, to: 14, by: 62 }], cost: 3000 } },
};
/** In a throw: when the other one is let go, and what it costs; `holds`: where it is until then. */
const THROWS = {
  throwing: { lets: 34, length: 52, damage: 130, push: 46, lift: 48, holds: [[0, 540]] },
  throwingf: { lets: 30, length: 52, damage: 118, push: 74, lift: 40, holds: [[0, 540], [12, 520], [30, 620]] },
  throwingb: { lets: 32, length: 60, damage: 112, push: -50, lift: 44, holds: [[0, 540], [12, 420], [32, -560]] },
  takingdown: { lets: 26, length: 56, damage: 100, push: 12, lift: 16, holds: [[0, 480], [26, 560]] },
  airthrowing: { lets: 26, length: 50, damage: 120, push: 34, lift: 30, holds: [[0, 420], [26, 480]] },
} as const;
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
  const marks = ['head', 'belly', 'head'] as const;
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
      strikes: [strike(sign, sign + 2, { height: last ? 'mid' : 'high', damage: STRING.damage[i]!, stun: STRING.stun[i]!, guard: last ? 16 : 12, push: STRING.push[i]!, reach, lift: last ? 40 : 0, cost: last ? 110 : 45, juggle: last ? 3 : 1, power: last ? 700 : 300, tall: 560, mark: marks[i]! })],
      slides: [{ from: 2, to: sign, by: last ? 14 : 8 }],
      cancel: { from: sign + 2, to: sign + 2 + STRING.gap + 6, into: last ? SPECIAL : [names[i + 1]!, ...STRING_OF] },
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
      return [name, { ...NONE, name, length, strikes: [strike(from, to, told)], clip, keys: fit(known?.seconds ?? length / TICKS, sign, hurts, from, to, length), ...(known?.touch && { touch: known.touch }), ...more }];
    }),
  ) as unknown as Sheet['attacks'];
  const throws = Object.fromEntries(
    Object.entries(THROWS).map(([name, { lets, length, damage, push, lift, holds }]): [string, Attack] => {
      const clip = find(facts, name);
      const at = clip?.blows[0]?.t ?? lets / TICKS;
      return [name, { ...NONE, name: name as AttackName, length, strikes: [strike(lets, lets, { height: 'throw', damage, push, lift, juggle: 3, power: 700 })], holds, clip: name, keys: fit(clip?.seconds ?? length / TICKS, at, at + 0.05, lets, lets + 3, length) }];
    }),
  ) as unknown as Sheet['attacks'];
  /** They strike nobody. */
  const still = (name: 'feint' | 'weave', length: number, more: Partial<Attack> = {}): Attack => ({ ...NONE, name, length, strikes: [], clip: name, keys: [[0, 0], [length, clips[name] ?? length / TICKS]], ...more });
  return {
    attacks: {
      ...short,
      ...throws,
      ...ownOf(facts),
      ...stringOf(facts),
      power1: greatOf(facts, 'power_1', 'power1'),
      power2: greatOf(facts, 'power_2', 'power2'),
      ultimate: greatOf(facts, 'ultimate', 'ultimate'),
      feint: still('feint', 9),
      weave: still('weave', 26, { under: [2, 16], slides: [{ from: 3, to: 14, by: 14 }], cancel: { from: 9, to: 22, into: ['body', 'axe', 'throw', 'throwf', 'throwb', 'takedown'], always: true } }),
      burst: { ...NONE, name: 'burst', length: 34, strikes: [strike(8, 12, { height: 'burst', push: 70, lift: 40, reach: 1150, tall: 1500, cost: 0, juggle: 0, power: 800 })], clip: 'burst', keys: fit(clips['burst'] ?? 34 / TICKS, 8 / TICKS, 12 / TICKS, 8, 12, 34) },
    },
    style: styleOf(facts),
    entrance: tick(clips['entrance'] ?? 0),
    victory: tick(clips['victory'] ?? 0),
    idle: Math.max(1, tick(clips['idle'] ?? 1)),
    clips,
  };
}
