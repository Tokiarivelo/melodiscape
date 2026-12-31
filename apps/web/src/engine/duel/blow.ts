/** What a blow is made of: when it hurts, how far, how much, what it may become. Whole numbers only; the blows themselves are in `sheet.ts` (everybody's) and in the files of the characters (`own.ts`). */
/** `over`: from above, crouching guard does not stop it. No guard stops the next three: `throw` misses who crouches, `grab` takes them by the legs and misses who jumps, `air` only takes who is in the air. */
export type Height = 'high' | 'mid' | 'low' | 'over' | 'throw' | 'grab' | 'air' | 'burst';
/** How the one who is struck takes it: what is shown, but for `slam`, which throws to the floor and up again, once a combo. */
export type Mark = 'head' | 'belly' | 'legs' | 'spin' | 'slam';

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
  readonly mark: Mark;
}
/** From these ticks on, a blow that touched may become one of these. */
export interface Cancel {
  readonly from: number;
  readonly to: number;
  readonly into: readonly AttackName[];
  /** Also when it touched nothing. */
  readonly always?: boolean;
  /** Also when it touched nothing, so many ticks later: buttons pressed one after the other always give one blow after the other. */
  readonly missed?: number;
}
/** What only one character has: its rules come with its clips (`own.ts`). */
export const OWN = ['own', 'ownf', 'ownb', 'ownd', 'ownrun', 'ownair'] as const;
export type OwnName = (typeof OWN)[number];
/** Punches and kicks at three heights, two of each: pressed one after the other in any order, each once, they make a chain (`fight.ts`). */
export const CHAIN = ['punch', 'punch2', 'punchup', 'punchup2', 'punchlow', 'punchlow2', 'kick', 'kick2', 'kickup', 'kickup2', 'kicklow', 'kicklow2'] as const;
export type ChainName = (typeof CHAIN)[number];
/** Given once in a chain: what makes every chain end. */
export const ONCE: readonly AttackName[] = [...CHAIN, 'airpunch', 'airkick', ...OWN];
export type CommonName =
  | ChainName | 'airpunch' | 'airkick'
  | 'light' | 'light2' | 'light3' | 'heavy' | 'launcher' | 'low' | 'sweep' | 'airlight' | 'airheavy' | 'throw' | 'throwing' | 'power1' | 'power2' | 'strike' | 'ultimate' | 'burst'
  | 'elbow' | 'hook' | 'backfist' | 'knee' | 'body' | 'axe' | 'headbutt' | 'flyknee' | 'slide' | 'lunge' | 'risekick' | 'riselow' | 'riposte' | 'answer' | 'dive' | 'feint' | 'weave'
  | 'throwf' | 'throwb' | 'takedown' | 'airthrow' | 'throwingf' | 'throwingb' | 'takingdown' | 'airthrowing';
export type AttackName = CommonName | OwnName;
export type Span = readonly [from: number, to: number];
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
  /** Between these ticks high blows and throws pass over it; low ones and throws under it. */
  readonly under?: Span;
  readonly over?: Span;
  /** In the air: it goes down (or up) by itself from this tick. */
  readonly leap?: { readonly at: number; readonly along: number; readonly up: number };
  /** Up to this tick, guard gives it up: a feint. */
  readonly feint?: number;
  /** Nothing touches it for so many ticks: somebody who rises. */
  readonly safe?: number;
  /** When it touched, up follows the other one in the air. */
  readonly jumps?: boolean;
  /** A hold that caught becomes this move. */
  readonly gives?: AttackName;
  /** In a hold: how far in front the other one is, by tick. Under nothing: behind. */
  readonly holds?: readonly (readonly [tick: number, apart: number])[];
  /** What is shown: a clip, and which second of it at which tick. */
  readonly clip: string;
  readonly keys: readonly (readonly [tick: number, seconds: number])[];
  /** For the picture: how far in front of the fighter its limb is at the contact, in heights. */
  readonly touch?: number;
}
const STRIKE: Strike = { from: 0, to: 0, height: 'high', damage: 0, stun: 18, guard: 12, push: 20, reach: 900, tall: 420, lift: 0, cost: 60, juggle: 1, power: 300, mark: 'head' };
export const strike = (from: number, to: number, more: Partial<Strike>): Strike => ({ ...STRIKE, from, to, ...more });
export const NONE = { slides: [], cancel: null, cost: 0, crouched: false } as const;
export const SPECIAL = ['power1', 'power2', 'strike'] as const;
/** What a quick blow may become. */
export const STRING_OF = ['heavy', 'launcher', 'low', 'sweep', 'knee', 'backfist', 'own', 'ownf', 'ownb', 'ownd', ...CHAIN, ...SPECIAL] as const;
/** What a punch or a kick may become. */
export const CHAIN_OF = [...CHAIN, 'own', 'ownf', 'ownb', 'ownd', ...SPECIAL] as const;
/** Clip shown at the pace of the blow: its sign on the sign, its recovery on the recovery. */
export const fit = (seconds: number, sign: number, hurts: number, from: number, to: number, length: number): Attack['keys'] => [[0, 0], [from, sign], [to, hurts], [length, seconds]];
