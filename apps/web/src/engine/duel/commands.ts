/**
 * What the buttons ask for, by what the fighter is doing: nine buttons only, so a direction, a dash, a jump or a parry changes the blow. The rows are read from the top, the first that fits is given;
 * the same table writes the list of moves in training.
 */
import { BUTTON } from './buttons';
import type { AttackName } from './blow';

/** `string`: a blow that touched may become another one. */
export type Where = 'stand' | 'string' | 'air' | 'dash' | 'backdash' | 'floor' | 'parry' | 'weave';
/** What is held with the button: a direction seen from the fighter, or guard. */
export type With = 'ahead' | 'behind' | 'down' | 'guard';
export type Command = readonly [name: AttackName, buttons: number, held?: With];

const { light, heavy, throw: grab } = BUTTON;
/** Both together: what only this character does. */
const BOTH = light | heavy;

const GROUND: readonly Command[] = [
  ['throwf', grab, 'ahead'],
  ['throwb', grab, 'behind'],
  ['takedown', grab, 'down'],
  ['throw', grab],
  ['throw', light, 'guard'],
  ['ownd', BOTH, 'down'],
  ['ownf', BOTH, 'ahead'],
  ['ownb', BOTH, 'behind'],
  ['own', BOTH],
  ['sweep', heavy, 'down'],
  ['launcher', heavy, 'ahead'],
  ['knee', heavy, 'guard'],
  ['backfist', heavy, 'behind'],
  ['heavy', heavy],
  ['low', light, 'down'],
  ['elbow', light, 'ahead'],
  ['hook', light, 'behind'],
  ['light', light],
];
export const COMMANDS: Readonly<Record<Where, readonly Command[]>> = {
  stand: GROUND,
  string: GROUND,
  dash: [['ownrun', BOTH], ['slide', heavy, 'down'], ['slide', light, 'down'], ['flyknee', heavy], ['headbutt', light], ...GROUND],
  backdash: [['lunge', heavy], ['lunge', light]],
  floor: [['risekick', heavy], ['riselow', light]],
  parry: [['answer', heavy], ['riposte', light]],
  weave: [['axe', heavy], ['body', light], ...GROUND.slice(0, 4)],
  air: [['airthrow', grab], ['ownair', BOTH], ['dive', heavy, 'down'], ['airheavy', heavy], ['airlight', light]],
};
/** In a string the same button again is the next blow of it. */
export const GOES_ON: Readonly<Partial<Record<AttackName, readonly AttackName[]>>> = { light: ['light2', 'light3'], elbow: ['light2', 'light3'], hook: ['light2', 'light3'], heavy: ['axe'] };
