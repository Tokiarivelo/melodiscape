/** What is written round a fight: gauges, time, what just happened. Rounded, so that two states that look the same are the same and nothing is written again for nothing. */
import type { Body, FightState, Match, NoteName } from './fight';
import { RULES, TICKS } from './rules';
import type { Pair } from './types';

export type Said = Exclude<NoteName, 'none'> | null;
export interface SideHud {
  /** Shares of the whole, in hundredths; power in hundredths of a bar. */
  readonly health: number;
  readonly power: number;
  readonly guard: number;
  readonly escape: boolean;
  readonly awake: boolean;
  readonly canAwake: boolean;
  /** Blows of the combo it is giving, and what they took. */
  readonly combo: number;
  readonly damage: number;
  readonly said: Said;
}
export interface Hud {
  readonly sides: Pair<SideHud>;
  readonly seconds: number;
  /** The entrances are not over. */
  readonly intro: boolean;
  readonly over: number;
  /** The victory is shown: the match can be left. */
  readonly ended: boolean;
}

const SHOWN = 55;
/** Said of the one who takes it, written beside the one who did it. */
const DONE: ReadonlySet<NoteName> = new Set(['counter', 'punish', 'broken', 'wall']);
const hundredths = (value: number, whole: number): number => (value <= 0 ? 0 : Math.max(1, Math.round((100 * value) / whole)));
const fresh = (f: Body, done: boolean): Said => (f.note !== 'none' && f.noteAge < SHOWN && DONE.has(f.note) === done ? f.note : null);

function side(f: Body, foe: Body): SideHud {
  return {
    health: hundredths(f.health, RULES.health),
    power: Math.floor((100 * f.power) / RULES.power.bar),
    guard: hundredths(f.guard, RULES.guard.most),
    escape: f.escape >= RULES.escape.full,
    awake: f.awake > 0,
    canAwake: f.awake === -1 && f.health > 0 && f.health * 1000 <= RULES.health * RULES.awakening.under,
    combo: foe.combo >= 2 ? foe.combo : 0,
    damage: foe.combo >= 2 ? foe.comboDamage : 0,
    said: fresh(foe, true) ?? fresh(f, false),
  };
}
export function hudOf(match: Match, state: FightState): Hud {
  return {
    sides: [side(state.a, state.b), side(state.b, state.a)],
    seconds: Math.max(0, Math.ceil((match.length - state.tick) / TICKS)),
    intro: state.intro > 0,
    over: state.over,
    ended: state.over !== 0 && state.since > RULES.after + TICKS,
  };
}
export function sameHud(a: Hud, b: Hud): boolean {
  const flat = ({ sides, ...rest }: Hud): unknown[] => [...Object.values(rest), ...Object.values(sides[0]), ...Object.values(sides[1])];
  const [x, y] = [flat(a), flat(b)];
  return x.every((value, i) => value === y[i]);
}
