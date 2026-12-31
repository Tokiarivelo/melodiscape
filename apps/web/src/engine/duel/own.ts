/**
 * The blows only one character has, read from its own file: `rule` in the extras of the clip, written by its cast module (`motion/cast/WHO.py`). Nothing of a file is believed: what is not a whole
 * number within bounds is left out with the whole blow, so that a wrong file loses a move and never a match.
 */
import { fit, NONE, OWN, SPECIAL, strike, STRING_OF, type Attack, type AttackName, type Height, type Mark, type OwnName, type Strike } from './blow';
import { TICKS } from './rules';
import type { FighterFacts } from './types';

const HEIGHTS: readonly Height[] = ['high', 'mid', 'low', 'over'];
const MARKS: readonly Mark[] = ['head', 'belly', 'legs', 'spin', 'slam'];
/** The most a file may ask for. */
const BOUNDS = {
  damage: [1, 120], stun: [0, 36], guard: [0, 24], push: [-90, 100], reach: [300, 1300], tall: [0, 1400], lift: [0, 80], cost: [0, 260], juggle: [1, 6], power: [0, 900],
} as const satisfies Partial<Record<keyof Strike, readonly [number, number]>>;
/** What it may become when it touched. */
const INTO: Readonly<Record<string, readonly AttackName[]>> = { special: SPECIAL, string: ['light2', ...STRING_OF], air: ['airpunch', 'airkick', 'airheavy', 'dive', 'airthrow'] };

type Told = Readonly<Record<string, unknown>>;
const isTold = (value: unknown): value is Told => typeof value === 'object' && value !== null && !Array.isArray(value);
const whole = (value: unknown, least: number, most: number): value is number => Number.isInteger(value) && (value as number) >= least && (value as number) <= most;
const span = (value: unknown, length: number): value is [number, number] => Array.isArray(value) && value.length === 2 && whole(value[0], 0, length) && whole(value[1], value[0], length);

function strikeOf(told: unknown, length: number): Strike | null {
  if (!isTold(told) || !span(told.at, length) || told.at[0] < 5 || !HEIGHTS.includes(told.height as Height)) return null;
  const more: Record<string, unknown> = { height: told.height };
  for (const [name, [least, most]] of Object.entries(BOUNDS)) {
    if (!(name in told)) continue;
    if (!whole(told[name], least, most)) return null;
    more[name] = told[name];
  }
  if ('mark' in told) {
    if (!MARKS.includes(told.mark as Mark)) return null;
    more.mark = told.mark;
  }
  return strike(told.at[0], told.at[1], more);
}

/** A blow from what its clip says, or null when something in it is not right. */
export function readOwn(name: OwnName, told: unknown, seconds: number, touch?: number): Attack | null {
  if (!isTold(told) || !whole(told.length, 20, 80) || !Array.isArray(told.strikes) || told.strikes.length < 1 || told.strikes.length > 4) return null;
  const { length } = told;
  const strikes = told.strikes.map((row) => strikeOf(row, length));
  if (strikes.some((s, i) => !s || (i > 0 && s.from <= (strikes[i - 1]?.to ?? length)))) return null;
  const blows = strikes as Strike[];
  const slides = Array.isArray(told.slides) ? told.slides : [];
  if (slides.length > 4 || !slides.every((row) => Array.isArray(row) && row.length === 3 && span([row[0], row[1]], length) && whole(row[2], -60, 60))) return null;
  for (const key of ['under', 'over']) if (key in told && !span(told[key], length)) return null;
  const { leap } = told;
  if (leap !== undefined && !(Array.isArray(leap) && leap.length === 3 && whole(leap[0], 1, length) && whole(leap[1], -40, 40) && whole(leap[2], -60, 60))) return null;
  const into = INTO[String(told.into)];
  // The clip was made with the times of the rule: it is shown as it is.
  return {
    ...NONE,
    name,
    length,
    strikes: blows,
    slides: slides.map(([from, to, by]: [number, number, number]) => ({ from, to, by })),
    cancel: into ? { from: blows.at(-1)!.from, to: Math.min(length - 1, blows.at(-1)!.to + 10), into } : null,
    ...('under' in told && { under: told.under as [number, number] }),
    ...('over' in told && { over: told.over as [number, number] }),
    ...(Array.isArray(leap) && { leap: { at: leap[0], along: leap[1], up: leap[2] } }),
    ...(touch && { touch }),
    jumps: told.jumps === true,
    clip: name,
    keys: fit(seconds, blows[0]!.from / TICKS, blows.at(-1)!.to / TICKS, blows[0]!.from, blows.at(-1)!.to, length),
  };
}

/** Ways of fighting that have combos and names of their own; the file says which one it is in the rule of `own`. */
export const STYLES = ['water', 'dance'] as const;
export type Style = (typeof STYLES)[number];
export const styleOf = ({ moves }: FighterFacts): Style | null => {
  const rule = moves.find((m) => m.name === 'own')?.rule;
  return (isTold(rule) && STYLES.find((style) => style === rule.style)) || null;
};

export function ownOf({ moves }: FighterFacts): Partial<Record<OwnName, Attack>> {
  return Object.fromEntries(OWN.flatMap((name) => {
    const clip = moves.find((m) => m.name === name);
    const blow = clip?.rule ? readOwn(name, clip.rule, clip.seconds, clip.touch) : null;
    return blow ? [[name, blow]] : [];
  }));
}
