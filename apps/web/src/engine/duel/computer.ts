/**
 * An opponent played by the computer. It sees what a player sees, late by a human time, and answers with the same buttons: it never reads what the other one presses, nor cheats with the gauges.
 * It has a way of fighting (`temper.ts`), knows combos and makes up others on the way. Its own chance comes from a seed, so a match against it can be played again.
 */
import type { AttackName } from './blow';
import { BUTTON } from './buttons';
import { combosOf, facing, PRESSES, type Combo, type Step } from './combos';
import type { Body, FightState, Match } from './fight';
import { Performer } from './follow';
import { RULES } from './rules';
import type { Attack, Sheet } from './sheet';
import { LEANS, MANNERS, TEMPERS, type Manner, type Opening, type Taste, type Temper } from './temper';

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
  /** The hardest combos it knows. */
  readonly grade: number;
}
const MINDS: Readonly<Record<Level, Mind>> = {
  easy: { late: 26, guards: 35, height: 40, parries: 0, breaks: 10, escapes: 10, goesOn: 40, acts: 32, grade: 1 },
  normal: { late: 18, guards: 65, height: 70, parries: 6, breaks: 35, escapes: 45, goesOn: 75, acts: 60, grade: 2 },
  hard: { late: 12, guards: 88, height: 92, parries: 18, breaks: 70, escapes: 85, goesOn: 94, acts: 85, grade: 3 },
};
/** Left to itself it changes its way of fighting after so many ticks. */
const MOOD = 1500;
const STRUCK: ReadonlySet<string> = new Set(['hit', 'air', 'thrown', 'held', 'dazed', 'stuck', 'floor', 'guarded', 'guardedlow']);

type Plan = readonly (readonly [buttons: number, ticks: number])[];
const { up, down, power, heavy, guard, throw: grab } = BUTTON;
const attackOf = (sheet: Sheet, act: string): Attack | undefined => (sheet.attacks as Readonly<Partial<Record<string, Attack>>>)[act];

export class Computer {
  private readonly mind: Mind;
  private seed: number;
  private readonly seen: Body[] = [];
  private plan: [number, number][] = [];
  private performs: Performer | null = null;
  private step = 0;
  private answered = '';
  /** Blows of its combo it has decided about. */
  private confirmed = 0;
  /** Keeps its power for the ultimate; decided again after each great move. */
  private saves: boolean;
  private temper: Temper | null = null;
  private mood = 0;

  constructor(
    level: Level,
    private readonly side: 0 | 1,
    seed = 1,
    /** Null: as it likes, and it changes on the way. */
    private readonly asked: Temper | null = null,
  ) {
    this.mind = MINDS[level];
    this.seed = seed | 0 || 1;
    this.saves = this.yes(60);
  }

  /** Buttons for the next tick. */
  play(match: Match, state: FightState): number {
    const [me, foe] = this.side === 0 ? [state.a, state.b] : [state.b, state.a];
    const sheet = match.sheets[this.side];
    this.seen.push(foe);
    if (this.seen.length > this.mind.late) this.seen.shift();
    if (state.over || state.intro > 0) return 0;
    const manner = MANNERS[this.feels(sheet)];
    if (this.performs) {
      if (STRUCK.has(me.act) || this.performs.over || (this.performs.at !== this.step && !this.yes(this.mind.goesOn))) this.performs = null;
      else {
        this.step = this.performs.at;
        return this.performs.play(me, foe);
      }
    }
    if (this.plan.length === 0) this.plan = this.think(match, sheet, manner, me, this.seen[0]!, foe).map(([b, t]) => [b, t]);
    // A combo has just begun.
    if (this.performs) return (this.performs as Performer).play(me, foe);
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
  private one<T>(all: readonly T[]): T | undefined {
    return all[Math.floor((this.dice() * all.length) / 100)];
  }
  private feels(sheet: Sheet): Temper {
    if (this.asked) return this.asked;
    if (!this.temper || --this.mood <= 0) {
      this.mood = MOOD;
      const leans = sheet.style ? LEANS[sheet.style] : [];
      this.temper = this.one(leans.length && this.yes(35) ? leans : TEMPERS)!;
    }
    return this.temper;
  }
  private pays(me: Body, sheet: Sheet, step: Step): boolean {
    const cost = step === 'ultimate' ? RULES.power.most : (attackOf(sheet, step)?.cost ?? 0);
    return cost === 0 || (me.power >= cost && (cost >= RULES.power.most || !this.saves));
  }
  /** The great move it can pay for and wants to: a power, the ultimate when it is full. */
  private great(me: Body): Plan | null {
    if (me.power < (this.saves ? RULES.power.most : RULES.power.bar)) return null;
    this.saves = this.yes(60);
    return me.power >= RULES.power.most ? [[power | heavy, 2], [0, 12]] : [[this.yes(35) ? down | power : power, 2], [0, 12]];
  }
  private perform(sheet: Sheet, combo: Combo, at: number, had: number): Plan {
    this.performs = new Performer(sheet, combo, at, had);
    this.step = at;
    return [];
  }

  /** Its blow touched: a combo it knows goes on from there, or one it makes up. */
  private goOn(sheet: Sheet, me: Body, foe: Body): Plan | null {
    const mine = attackOf(sheet, me.act);
    if (!mine) return null;
    const known = combosOf(sheet.style).flatMap((c) => {
      const at = c.blows.indexOf(me.act as Step);
      return c.grade <= this.mind.grade && at >= 0 && at + 1 < c.blows.length && c.blows.slice(at + 1).every((b) => this.pays(me, sheet, b)) ? [[c, at + 1] as const] : [];
    });
    const chosen = known.length && this.yes(65) ? this.one(known) : null;
    if (chosen) return this.perform(sheet, chosen[0], chosen[1], foe.combo);
    const next = this.one((mine.cancel?.into ?? []).filter((n: AttackName) => attackOf(sheet, n) && PRESSES[n] && this.pays(me, sheet, n)));
    if (!next) return null;
    if (attackOf(sheet, next)!.cost) this.saves = this.yes(60);
    return [...this.pressed(me, next), [0, 5]];
  }
  private pressed(me: Body, step: Step): Plan {
    const all = PRESSES[step] ?? [0];
    return all.map((b, i) => [facing(b, me.face), i === all.length - 1 ? 2 : 1] as const);
  }
  private open(sheet: Sheet, me: Body, taste: Taste): Plan {
    const [ahead, behind] = me.face > 0 ? [BUTTON.right, BUTTON.left] : [BUTTON.left, BUTTON.right];
    const can = taste.filter(([, names]) => names.every((n) => !(n.startsWith('own') && !attackOf(sheet, n))));
    let pick = (this.dice() * can.reduce((sum, [often]) => sum + often, 0)) / 100;
    const names = (can.find(([often]) => (pick -= often) < 0) ?? can[0]!)[1];
    const first = names[0]!;
    return names.flatMap((name: Opening): Plan => {
      switch (name) {
        case 'guards': return [[guard | (this.yes(45) ? down : 0), 16]];
        case 'great': return this.great(me) ?? [[ahead, 9]];
        case 'walk': return [[ahead, 12]];
        case 'wait': return [[this.yes(40) ? behind : 0, 12]];
        case 'dash': return [[ahead, 1], [0, 1], [ahead, names.length > 1 ? 7 : 12]];
        case 'backdash': return [[behind, 1], [0, 1], [behind, 1], [0, 9]];
        case 'weave': return [[down, 1], [0, 1], [down, 2], [0, 7]];
        case 'jump': return [[up | ahead, 3], [0, 13]];
        // A heavy blow given up in its sign.
        case 'feint': return [[heavy, 2], [0, 3], [guard, 2], [0, 5]];
        case 'lunge': return first === 'lunge' ? [[behind, 1], [0, 1], [behind, 1], [0, 9], [heavy, 2], [0, 8]] : [...this.pressed(me, name), [0, 8]];
        default: return [...this.pressed(me, name), [0, 7]];
      }
    });
  }

  /** `was`: the other one as it was seen; where it stands is told by its body now, which a player follows without thinking. */
  private think(match: Match, sheet: Sheet, manner: Manner, me: Body, was: Body, now: Body): Plan {
    const { mind } = this;
    const [ahead, behind] = me.face > 0 ? [BUTTON.right, BUTTON.left] : [BUTTON.left, BUTTON.right];
    const far = Math.abs(now.x - me.x);
    const theirs = attackOf(match.sheets[this.side === 0 ? 1 : 0], was.act);
    const key = `${me.act}:${was.act}`;
    const first = key !== this.answered;
    this.answered = key;

    if (me.act === 'thrown') return first && this.yes(mind.breaks) ? [[grab, 2], [0, 2]] : [[0, 3]];
    if (me.act === 'hit' || me.act === 'air') return first && me.escape >= RULES.escape.full && me.combo >= 2 && this.yes(mind.escapes) ? [[guard, 2], [0, 4]] : [[0, 3]];
    if (me.act === 'floor') return this.yes(mind.acts / 3) && far < 1000 ? [...this.pressed(me, this.yes(50) ? 'riselow' : 'risekick'), [0, 8]] : [[this.yes(50) ? ahead : behind, 4]];
    if (me.act === 'parry') {
      if (!first || !this.yes(mind.goesOn)) return [[0, 3]];
      const answers = combosOf(sheet.style).filter((c) => c.from === 'parry' && c.grade <= mind.grade && c.blows.every((b) => this.pays(me, sheet, b)));
      const chosen = this.yes(70) ? this.one(answers) : undefined;
      return chosen ? this.perform(sheet, chosen, 0, 0) : [...this.pressed(me, this.yes(50) ? 'riposte' : 'answer'), [0, 6]];
    }
    // Its own blow is being given.
    const mine = attackOf(sheet, me.act);
    if (now.combo === 0) this.confirmed = 0;
    if (mine && me.act !== 'weave') {
      if (me.touched === 1 && now.combo > this.confirmed) {
        this.confirmed = now.combo;
        return (this.yes(mind.goesOn) ? this.goOn(sheet, me, now) : null) ?? [[0, 3]];
      }
      // Guarded or missed: a punch or a kick may go on all the same, at another height.
      const cancel = mine.cancel;
      if (first && cancel?.missed && this.yes(mind.acts / 3)) return [[0, Math.max(1, cancel.from + cancel.missed - me.t - 2)], ...this.pressed(me, this.one(['punch', 'kick', 'punchlow', 'kicklow', 'kickup', 'punchup'] as const)!), [0, 4]];
      return [[0, 2]];
    }
    // A blow it sees coming, near enough to hurt.
    if (theirs?.strikes.length && was.t <= (theirs.strikes.at(-1)?.to ?? 0) && far < (theirs.strikes[0]?.reach ?? 0) + 250 && this.yes((mind.guards * (100 + manner.guards)) / 100)) {
      const height = theirs.strikes[0]?.height;
      if (height === 'throw' || height === 'grab') return [[up | behind, 4], [0, 8]];
      const low = (height === 'low') === this.yes(mind.height);
      if (mind.parries && this.yes(mind.parries + manner.parries)) return [[0, 2], [guard | (low ? down : 0), 8]];
      return [[guard | (low ? down : 0), 10]];
    }
    if (me.awake === -1 && me.health * 1000 <= RULES.health * RULES.awakening.under && far < 1100 && this.yes(40)) return [[guard, 1], [guard | power, 2], [0, 10]];
    if (was.act === 'floor' || was.act === 'rise') return this.yes(50) ? [[ahead, 6]] : [[0, 8]];
    // Somebody who falls near may be taken again.
    if (now.act === 'air' && now.y > 500 && far < 900 && first && this.yes(mind.goesOn / 2)) return [[up | ahead, 3], [0, 6], ...this.pressed(me, this.one(['airthrow', 'airlight', 'airpunch', 'airkick', 'ownair'] as const)!), [0, 6]];
    // Somebody who jumps near may be caught there.
    if (now.act === 'jump' && now.y > 100 && far < 900 && this.yes(mind.goesOn / 8)) return [[up, 3], [0, 3], ...this.pressed(me, 'airthrow'), [0, 6]];
    // What is too quick to be seen is guessed, as everybody does.
    if (far < 1000 && this.yes(((mind.guards * (100 + manner.guards)) / 100) / 4)) return [[guard | (this.yes(40) ? down : 0), 16]];
    if (!this.yes((mind.acts * (100 + manner.acts)) / 100)) return this.yes(60) ? [[this.yes(65) ? ahead : behind, 10]] : [[0, 8]];

    if (was.act === 'dazed') return far > 800 ? [[ahead, 1], [0, 1], [ahead, 8]] : (this.great(me) ?? [[ahead | heavy, 2], [0, 14]]);
    // Behind a guard there is always a way for the hands.
    const guarding = was.act === 'guard' || was.act === 'guardlow' || was.act === 'guarded';
    if (guarding && far < 950 && this.yes(28)) return [...this.pressed(me, this.one(['throw', 'throwf', 'throwb', 'takedown'] as const)!), [0, 12]];
    return this.open(sheet, me, far > 1500 ? manner.far : far > 950 ? manner.mid : manner.near);
  }
}
