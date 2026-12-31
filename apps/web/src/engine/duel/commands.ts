/**
 * What the buttons ask for, by what the fighter is doing: eleven buttons only, so a direction, a dash, a jump or a parry changes the blow. The rows are read from the top, the first that fits is given;
 * the same table writes the list of moves in training.
 */
import { BUTTON } from './buttons';
import type { AttackName } from './blow';

/** `string`: a blow that touched may become another one. */
export type Where = 'stand' | 'string' | 'air' | 'dash' | 'backdash' | 'floor' | 'parry' | 'weave';
/** What is held with the button: a direction seen from the fighter, or guard. */
export type With = 'ahead' | 'behind' | 'up' | 'down' | 'guard';
export type Command = readonly [name: AttackName, buttons: number, held?: With];

const { light, heavy, punch, kick, throw: grab } = BUTTON;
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
  ['punchup', punch, 'up'],
  ['punchlow', punch, 'down'],
  ['punch', punch],
  ['kickup', kick, 'up'],
  ['kicklow', kick, 'down'],
  ['kick', kick],
];
export const COMMANDS: Readonly<Record<Where, readonly Command[]>> = {
  stand: GROUND,
  string: GROUND,
  dash: [['ownrun', BOTH], ['slide', heavy, 'down'], ['slide', light, 'down'], ['flyknee', heavy], ['headbutt', light], ['slide', kick, 'down'], ['flyknee', kick], ['headbutt', punch], ...GROUND],
  backdash: [['lunge', heavy], ['lunge', light], ['lunge', punch], ['lunge', kick]],
  floor: [['risekick', heavy], ['riselow', light], ['risekick', kick], ['riselow', punch]],
  parry: [['answer', heavy], ['riposte', light], ['answer', kick], ['riposte', punch]],
  weave: [['axe', heavy], ['body', light], ['axe', kick], ['body', punch], ...GROUND.slice(0, 4)],
  air: [['airthrow', grab], ['ownair', BOTH], ['dive', heavy, 'down'], ['airheavy', heavy], ['airlight', light], ['dive', kick, 'down'], ['airkick', kick], ['airpunch', punch]],
};
/** The button each quick or strong blow is asked with: the other one, a moment later, makes it a blow of one's own. */
const ASKED_WITH = new Map<string, number>(Object.values(COMMANDS).flat().filter(([, buttons]) => buttons === light || buttons === heavy).reverse().map(([name, buttons]) => [name, buttons]));
for (const name of ['light2', 'light3']) ASKED_WITH.set(name, light);
export const otherOf = (act: string): number => BOTH & ~(ASKED_WITH.get(act) ?? BOTH);

/** In a string the same button again is the next blow of it. */
export const GOES_ON: Readonly<Partial<Record<AttackName, readonly AttackName[]>>> = { punch: ['punch2'], punchup: ['punchup2'], punchlow: ['punchlow2'], kick: ['kick2'], kickup: ['kickup2'], kicklow: ['kicklow2'], light: ['light2', 'light3'], elbow: ['light2', 'light3'], hook: ['light2', 'light3'], heavy: ['axe'] };
