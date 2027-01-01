/**
 * Combos: what training shows and asks for, what the computer plays, what the tests hold to its word. When each button is pressed was found by the rules themselves (`scripts/duel-combos.mjs --write`,
 * `combo-times.ts`), never by hand.
 */
import { BUTTON } from './buttons';
import type { AttackName } from './blow';
import { COMBO_TIMES, type ComboTold } from './combo-times';
import type { Style } from './own';
import type { Sheet } from './sheet';

const { left: behind, right: ahead, up, down, light, heavy, power, guard, throw: grab, punch, kick } = BUTTON;
const both = light | heavy;
/** Steps that strike nobody: what follows is another blow. */
export const STEPS = ['jump', 'dash', 'weave', 'backdash'] as const;
export type Step = AttackName | (typeof STEPS)[number];
export const isStep = (name: string): boolean => (STEPS as readonly string[]).includes(name);

/** What is pressed for each, seen by a fighter who looks to the right; several: one after the other. */
export const PRESSES: Readonly<Partial<Record<Step, readonly number[]>>> = {
  light: [light], light2: [light], light3: [light], heavy: [heavy], axe: [heavy], elbow: [ahead | light], hook: [behind | light], launcher: [ahead | heavy], backfist: [behind | heavy], low: [down | light], sweep: [down | heavy], knee: [guard | heavy],
  punch: [punch], punch2: [punch], punchup: [up | punch], punchup2: [up | punch], punchlow: [down | punch], punchlow2: [down | punch], kick: [kick], kick2: [kick], kickup: [up | kick], kickup2: [up | kick], kicklow: [down | kick], kicklow2: [down | kick],
  jump: [up], dash: [ahead, 0, ahead], weave: [down, 0, down], backdash: [behind, 0, behind],
  airlight: [light], airheavy: [heavy], airpunch: [punch], airkick: [kick], dive: [down | heavy], airthrow: [grab], headbutt: [light], flyknee: [heavy], slide: [down | heavy], body: [light], lunge: [heavy], riselow: [light], risekick: [heavy], riposte: [light], answer: [heavy],
  power1: [power], power2: [down | power], strike: [power | heavy], ultimate: [power | heavy], burst: [guard | power],
  throw: [grab], throwf: [ahead | grab], throwb: [behind | grab], takedown: [down | grab],
  own: [both], ownf: [ahead | both], ownb: [behind | both], ownd: [down | both], ownrun: [both], ownair: [both],
};
export const facing = (buttons: number, face: number): number => (face > 0 ? buttons : (buttons & ~3) | (buttons & behind ? ahead : 0) | (buttons & ahead ? behind : 0));

/** Where it begins: in front of somebody who stands, against the end of the stage, after a parry, in the sign of the other one's blow. */
export type From = 'near' | 'corner' | 'parry' | 'counter';
export interface Combo {
  readonly id: string;
  /** Whose; null: everybody's. */
  readonly style: Style | null;
  readonly from: From;
  /** 1 easy, 3 hard. */
  readonly grade: 1 | 2 | 3;
  readonly blows: readonly Step[];
}
const combo = (id: string, grade: Combo['grade'], blows: string, from: From = 'near', style: Style | null = null): Combo => ({ id, style, from, grade, blows: blows.split(' ') as Step[] });

export const COMBOS: readonly Combo[] = [
  // Buttons one after the other.
  combo('plain', 1, 'light light2 light3'),
  combo('door', 1, 'elbow light2 light3'),
  combo('feet', 1, 'low low sweep'),
  combo('hammer', 1, 'heavy axe'),
  combo('fists', 1, 'punch punch2 punchup'),
  combo('legs', 1, 'kick kick2'),
  combo('ladder', 1, 'kicklow kick kickup'),
  combo('stairs', 2, 'punchup punch punchlow kicklow'),
  combo('sixbeats', 2, 'punch kick punch2 kicklow kickup'),
  combo('rain', 2, 'punchlow punchlow2 punch punch2 punchup punchup2'),
  combo('dig', 2, 'weave body launcher'),
  combo('uplight', 2, 'light light2 launcher jump airlight airheavy'),
  combo('upfists', 3, 'punch punchup punchup2 jump airpunch airkick'),
  combo('kneelift', 3, 'knee launcher jump airlight dive'),
  combo('headfirst', 3, 'dash headbutt light2 launcher power1'),
  combo('kind', 1, 'riposte light2 light3', 'parry'),
  combo('sky', 3, 'answer jump airlight airthrow', 'parry'),
  combo('window', 3, 'elbow knee launcher power1', 'counter'),
  combo('wall', 2, 'light light2 heavy axe', 'corner'),
  combo('mill', 3, 'kick punch kickup punch2 kicklow kicklow2', 'corner'),
  combo('lastword', 3, 'light light2 heavy ultimate'),
  combo('tide', 1, 'light light2 ownf', 'near', 'water'),
  combo('undertow', 2, 'ownb light2 light3', 'near', 'water'),
  combo('backwash', 2, 'heavy ownf power1', 'near', 'water'),
  combo('whirlpool', 1, 'low ownd', 'near', 'water'),
  combo('breaker', 3, 'light launcher jump airlight ownair', 'near', 'water'),
  combo('swell', 2, 'punch kick ownf power2', 'near', 'water'),
  combo('springtide', 3, 'riposte ownf ultimate', 'parry', 'water'),
  combo('onbeat', 1, 'light light2 own', 'near', 'dance'),
  combo('offbeat', 1, 'elbow ownb', 'near', 'dance'),
  combo('needle', 1, 'low ownd', 'near', 'dance'),
  combo('chorus', 2, 'kicklow kick kickup own', 'near', 'dance'),
  combo('freezeframe', 3, 'dash ownrun jump airlight airheavy', 'near', 'dance'),
  combo('syncope', 3, 'light light2 launcher jump ownair', 'near', 'dance'),
  combo('encore', 3, 'riposte own ultimate', 'parry', 'dance'),
];
/** By what a fighter plays its combos: its style, or, for one without blows of its own, the instants at which the blows of its first power fall (the only thing of `COMBOS` that its file changes). */
export const rhythmOf = ({ style, attacks }: Pick<Sheet, 'style' | 'attacks'>): string => style ?? `at${attacks.power1?.strikes.map(({ from }) => from).join('_') ?? ''}`;
/** When its buttons are pressed and what it takes; null: this fighter cannot do it. */
export const toldOf = (sheet: Pick<Sheet, 'style' | 'attacks'>, { id }: Pick<Combo, 'id'>): ComboTold | null | undefined => {
  const told = COMBO_TIMES[rhythmOf(sheet)]?.[id];
  return told === undefined ? COMBO_TIMES.water?.[id] : told;
};
/** What a fighter can play: everybody's, then its own. */
export const combosOf = (sheet: Pick<Sheet, 'style' | 'attacks'>): readonly Combo[] => COMBOS.filter((c) => (c.style === null ? toldOf(sheet, c) !== null : c.style === sheet.style));
