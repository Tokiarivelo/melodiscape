/**
 * An opponent played by the computer. It sees what a player sees, late by a human time, and answers with the same buttons: it never reads what the other one presses, nor cheats with the gauges.
 * Its own chance comes from a seed, so a match against it can be played again.
 */
import { BUTTON } from './buttons';
import type { Body, FightState, Match } from './fight';
import { RULES } from './rules';
import type { Attack } from './sheet';

export type Level = 'easy' | 'normal' | 'hard';
interface Mind {
  /** Ticks before it sees. */
  readonly late: number;
  /** In a hundred: guards a blow it sees, on the right height, parries, breaks a throw, escapes, goes on with a combo; how often it does something when it could. */
  readonly guards: number;
  readonly height: number;
  readonly parries: number;
  readonly breaks: number;
  readonly escapes: number;
  readonly goesOn: number;
  readonly acts: number;
}
const MINDS: Readonly<Record<Level, Mind>> = {
  easy: { late: 26, guards: 35, height: 40, parries: 0, breaks: 10, escapes: 10, goesOn: 40, acts: 35 },
  normal: { late: 18, guards: 65, height: 70, parries: 6, breaks: 35, escapes: 45, goesOn: 75, acts: 60 },
  hard: { late: 12, guards: 88, height: 92, parries: 18, breaks: 70, escapes: 85, goesOn: 95, acts: 85 },
};

type Plan = readonly (readonly [buttons: number, ticks: number])[];
const { left, right, up, down, light, heavy, power, guard, throw: grab } = BUTTON;

export class Computer {
  private readonly mind: Mind;
  private seed: number;
  private readonly seen: Body[] = [];
  private plan: [number, number][] = [];
  private answered = '';
  /** Keeps its power for the ultimate; decided again after each great move. */
  private saves: boolean;

  constructor(
    level: Level,
    private readonly side: 0 | 1,
    seed = 1,
  ) {
    this.mind = MINDS[level];
    this.seed = seed | 0 || 1;
    this.saves = this.yes(60);
  }

  /** Buttons for the next tick. */
  play(match: Match, state: FightState): number {
    const [me, foe] = this.side === 0 ? [state.a, state.b] : [state.b, state.a];
    this.seen.push(foe);
    if (this.seen.length > this.mind.late) this.seen.shift();
    if (state.over || state.intro > 0) return 0;
    if (this.plan.length === 0) this.plan = this.think(match, me, this.seen[0]!, foe).map(([b, t]) => [b, t]);
    const now = this.plan[0];
    if (!now) return 0;
    if (--now[1] <= 0) this.plan.shift();
    return now[0];
  }

  /** 0-99. */
  private dice(): number {
    let x = this.seed;
    x ^= x << 13;
    x ^= x >>> 17;
    x ^= x << 5;
    this.seed = x;
    return (x >>> 0) % 100;
  }
  private yes(inHundred: number): boolean {
    return this.dice() < inHundred;
  }
  /** The great move it can pay for and wants to: a power, the ultimate when it is full. */
  private great(me: Body): Plan | null {
    if (me.power < (this.saves ? RULES.power.most : RULES.power.bar)) return null;
    this.saves = this.yes(60);
    return me.power >= RULES.power.most ? [[power | heavy, 2], [0, 12]] : [[this.yes(35) ? down | power : power, 2], [0, 12]];
  }

  /** `was`: the other one as it was seen; where it stands is told by its body now, which a player follows without thinking. */
  private think(match: Match, me: Body, was: Body, now: Body): Plan {
    const { mind } = this;
    const [ahead, behind] = me.face > 0 ? [right, left] : [left, right];
    const far = Math.abs(now.x - me.x);
    const sheets = match.sheets;
    const theirs = (sheets[this.side === 0 ? 1 : 0].attacks as Readonly<Partial<Record<string, Attack>>>)[was.act];
    const key = `${me.act}:${was.act}`;
    const first = key !== this.answered;
    this.answered = key;

    if (me.act === 'thrown') return first && this.yes(mind.breaks) ? [[grab, 2], [0, 2]] : [[0, 3]];
    if (me.act === 'hit' || me.act === 'air') return first && me.escape >= RULES.escape.full && me.combo >= 2 && this.yes(mind.escapes) ? [[guard, 2], [0, 4]] : [[0, 3]];
    if (me.act === 'floor') return [[this.yes(50) ? ahead : behind, 4]];
    // Its own blow touched: the string goes on, a launcher is followed in the air.
    if (me.touched === 1 && this.yes(mind.goesOn)) {
      if (me.act === 'light' || me.act === 'light2') return me.act === 'light2' && this.yes(30) ? [[ahead | heavy, 2], [0, 6]] : [[light, 2], [0, 3]];
      const great = me.act === 'light3' || me.act === 'heavy' || me.act === 'launcher' ? this.great(me) : null;
      if (great) return great;
    }
    // A blow it sees coming, near enough to hurt.
    if (theirs && was.t <= (theirs.strikes.at(-1)?.to ?? 0) && far < (theirs.strikes[0]?.reach ?? 0) + 250 && this.yes(mind.guards)) {
      const height = theirs.strikes[0]?.height;
      if (height === 'throw') return [[up | behind, 4], [0, 8]];
      const low = (height === 'low') === this.yes(mind.height);
      if (this.yes(mind.parries)) return [[0, 2], [guard | (low ? down : 0), 8]];
      return [[guard | (low ? down : 0), 10]];
    }
    if (me.awake === -1 && me.health * 1000 <= RULES.health * RULES.awakening.under && far < 1100 && this.yes(40)) return [[guard, 1], [guard | power, 2], [0, 10]];
    if (was.act === 'floor' || was.act === 'rise') return this.yes(50) ? [[ahead, 6]] : [[0, 8]];
    // What is too quick to be seen is guessed, as everybody does.
    if (far < 1000 && this.yes(mind.guards / 4)) return [[guard | (this.yes(40) ? down : 0), 16]];
    if (!this.yes(mind.acts)) return this.yes(60) ? [[this.yes(65) ? ahead : behind, 10]] : [[0, 8]];

    if (was.act === 'dazed') return far > 800 ? [[ahead, 1], [0, 1], [ahead, 8]] : (this.great(me) ?? [[ahead | heavy, 2], [0, 14]]);
    if (far > 1500) return this.yes(55) ? [[ahead, 1], [0, 1], [ahead, 12]] : [[ahead, 14]];
    if (far > 950) {
      const pick = this.dice();
      const great = pick < 14 ? this.great(me) : null;
      if (great) return great;
      if (pick < 34) return [[up | ahead, 3], [0, 14], [heavy, 2], [0, 10]];
      if (pick < 50) return [[heavy, 2], [0, 12]];
      return [[ahead, 9]];
    }
    const pick = this.dice();
    const guarding = was.act === 'guard' || was.act === 'guardlow' || was.act === 'guarded';
    if (pick < (guarding ? 38 : 14)) return [[grab, 2], [0, 12]];
    if (pick < 58) return [[light, 2], [0, 7]];
    if (pick < 70) return [[down | light, 2], [0, 8]];
    if (pick < 78) return [[down | heavy, 2], [0, 14]];
    if (pick < 87) return [[ahead | heavy, 2], [0, 12]];
    if (pick < 94) return [[behind, 1], [0, 1], [behind, 8]];
    return [[behind | guard, 14]];
  }
}
