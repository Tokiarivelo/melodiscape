/** When each part of a figure gets its clay, its shape, its detail and its paint, pure. Places are in heights of the figure: `x`, `z` from its axis, `y` from the floor. */
import { beatAt, type MakingPlan } from './plan';
import type { ForgeStageSpan } from '../forge/types';

/** What a part is, read in its name. */
export type PartKind = 'plinth' | 'body' | 'skin' | 'hair' | 'prop' | 'detail' | 'eye';

const RULES: readonly (readonly [RegExp, PartKind])[] = [
  [/(^|_)plinth/, 'plinth'],
  [/^(eye|iris|sclera|pupil|glint|lash|lid|mouth|teeth|tongue|brow|crease)/, 'eye'],
  [/(shield|sword|blade|staff|spear|(^|_)lamp|player|record|phones|cable|(^|_)ring($|_)|prop_)/, 'prop'],
  [/(button|stud|gem|ruby|medal|buckle|clasp|toggle|knob|lace|piping|trim|(^|_)point|badge|chain|key|boss|rose|flap|loop|fly|hem|earring|heart|pearl|flower|twig|epaulette|bootring|fan)/, 'detail'],
  [/(hair|beard|braid|puff)/, 'hair'],
  [/^(head|hand|arm|top_arm|top_skin|ear)/, 'skin'],
];

export function partKind(name: string): PartKind {
  const bare = name.replace(/^(skin|face)_/, '').toLowerCase();
  return RULES.find(([rule]) => rule.test(bare))?.[1] ?? 'body';
}

/** `n` strokes on the onsets of a chapter: every onset has its share of them, and the ones of one onset follow each other closely. */
export function strokes(stage: ForgeStageSpan, n: number, tail = 0): number[] {
  const end = stage.end - tail;
  const events = stage.events.filter((e) => e < end);
  if (n <= 0) return [];
  // Too few onsets for the number of strokes, or none: even steps between them.
  const wanted = Math.min(n, Math.max(6, Math.ceil((end - stage.start) * 1.6)));
  const marks = [...events];
  while (marks.length < wanted) {
    const all = [stage.start, ...marks, end];
    let at = 0;
    for (let i = 1; i < all.length - 1; i++) if (all[i + 1]! - all[i]! > all[at + 1]! - all[at]!) at = i;
    marks.splice(at, 0, (all[at]! + all[at + 1]!) / 2);
  }
  return Array.from({ length: n }, (_, i) => {
    const place = (i * marks.length) / n;
    const k = Math.floor(place);
    const next = marks[k + 1] ?? end;
    return marks[k]! + (place - k) * 0.75 * (next - marks[k]!);
  });
}

/** Turns of the tool round the figure while it is shaped. */
export const SHAPE_TURNS = 6;
/** Seconds between the last cut and the end of its chapter. */
const SHAPE_TAIL = 0.35;

/** How far along its spiral the tool is when it cuts this place, 0-1. */
export function spiralAt(x: number, y: number, z: number): number {
  const a = Math.atan2(z, x) / (Math.PI * 2) + 0.5;
  const turn = Math.round(Math.min(1, Math.max(0, y)) * SHAPE_TURNS - a);
  return Math.min(1, Math.max(0, (turn + a + 1) / (SHAPE_TURNS + 2)));
}

/** The tool goes fast at the start of a beat and slows down before the next one: the seconds a share of the way takes. */
export function strokeTime(plan: MakingPlan, stage: ForgeStageSpan, share: number): number {
  const t = stage.start + share * (stage.end - SHAPE_TAIL - stage.start);
  const { beats } = plan;
  const k = Math.floor(beatAt(beats, t));
  const a = beats[k];
  const b = beats[k + 1];
  if (a === undefined || b === undefined || a < stage.start || b > stage.end) return t;
  return a + (b - a) * ((t - a) / (b - a)) ** 1.7;
}

/** Paint runs faster down than up. */
export function paintWay(dx: number, dy: number, dz: number): number {
  return Math.hypot(dx, dy > 0 ? dy * 1.45 : dy * 0.72, dz);
}
/** Heights a second the paint covers. */
export const PAINT_SPEED = 0.42;

/** The order the kinds are painted in: the eyes come last, the figure looks at us when all is done. */
export const PAINT_ORDER: readonly PartKind[] = ['body', 'prop', 'skin', 'hair', 'detail', 'eye'];
/** Clay goes from the feet up; hair waits for the skull, what is held waits for the hands. */
export const CLAY_WAIT: Readonly<Record<PartKind, number>> = { plinth: -1, body: 0, skin: 0, hair: 0.42, prop: 1.15, detail: 0, eye: 0 };
