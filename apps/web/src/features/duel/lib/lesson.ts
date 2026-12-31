/** Training: a combo to learn. It is shown by a performer who holds our side, then ours to do; every blow that touches in its place is counted. */
import { BUTTON } from '@/engine/duel/buttons';
import { combosOf, type Combo } from '@/engine/duel/combos';
import { begin, type FightState, type Match } from '@/engine/duel/fight';
import { Follow, Performer } from '@/engine/duel/follow';
import { RULES } from '@/engine/duel/rules';
import type { Player } from './arena';
import { DUMMY, type Dummy } from './dummies';

export interface LessonTold {
  readonly combo: Combo | null;
  /** Steps done. */
  readonly at: number;
  /** The performer has our side. */
  readonly shows: boolean;
  /** Done by the player at this very moment, until something else begins. */
  readonly won: boolean;
}
const NONE: LessonTold = { combo: null, at: 0, shows: false, won: false };
/** How long a combo that was done stays written, and how long one waits before it is shown. */
const STAYS = 110;
const WAITS = 20;

export class Lesson {
  private told: LessonTold = NONE;
  private follow: Follow | null = null;
  private performer: Performer | null = null;
  private wait = 0;
  private since = 0;
  /** Both go back to their places at the next tick. */
  private back = false;
  private readonly listeners = new Set<() => void>();

  constructor(
    private readonly match: Match,
    /** Hears of a combo that the player did. */
    private readonly won: (id: string) => void = () => {},
  ) {}
  get combos(): readonly Combo[] {
    return combosOf(this.match.sheets[0].style);
  }

  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };
  now = (): LessonTold => this.told;
  private tell(next: Partial<LessonTold>): void {
    if (Object.entries(next).every(([key, value]) => this.told[key as keyof LessonTold] === value)) return;
    this.told = { ...this.told, ...next };
    for (const listener of this.listeners) listener();
  }

  choose(combo: Combo | null): void {
    this.performer = null;
    this.follow = combo && new Follow(this.match.sheets[0], combo);
    this.back = combo !== null;
    this.tell({ combo, at: 0, shows: false, won: false });
  }
  show(): void {
    const { combo } = this.told;
    if (!combo) return;
    this.follow = new Follow(this.match.sheets[0], combo);
    this.performer = new Performer(this.match.sheets[0], combo);
    this.wait = WAITS;
    this.back = true;
    this.tell({ at: 0, shows: true, won: false });
  }

  /** Where the combo begins, both with everything they can spend. */
  tend(state: FightState): FightState {
    const { combo } = this.told;
    if (!combo || !this.back) return state;
    this.back = false;
    const placed = begin(this.match);
    const x = combo.from === 'corner' ? RULES.stage : 320;
    // The place keeps the marks it has.
    return { ...placed, clock: state.clock, scars: state.scars, walls: state.walls, a: { ...placed.a, x: x - 640, power: RULES.power.most }, b: { ...placed.b, x } };
  }

  /** Our side: ours, or the performer's. */
  readonly ours = (hands: Player): Player => (match, state) => {
    const { performer } = this;
    const { combo } = this.told;
    if (!performer || !combo) return hands(match, state);
    if (performer.over) return 0;
    if (this.wait > 0) {
      this.wait--;
      return 0;
    }
    const { a, b } = state;
    if (performer.at === 0 && combo.from === 'parry' && a.act !== 'parry' && !performer.begun) return b.act === 'heavy' && b.t >= (match.sheets[1].attacks.heavy.strikes[0]?.from ?? 0) - 4 ? BUTTON.guard : 0;
    if (performer.at === 0 && combo.from === 'counter' && b.act !== 'heavy' && !performer.begun) return 0;
    return performer.play(a, b);
  };
  /** The other side: gives the blow that a parry or a counter needs, else stands to be struck, or does what was chosen. */
  readonly theirs = (dummy: () => Dummy): Player => (match, state) => {
    const { combo, shows } = this.told;
    if (!combo) return DUMMY[dummy()](match, state);
    if (combo.from !== 'parry' && combo.from !== 'counter') return 0;
    if (!shows) return state.b.combo > 0 ? 0 : DUMMY.blow(match, state);
    return this.wait === 0 && state.a.act === 'idle' && state.b.act === 'idle' && this.performer?.at === 0 && !this.performer.begun ? BUTTON.heavy : 0;
  };

  /** After each tick. */
  see({ a, b }: FightState): void {
    const { follow, told } = this;
    if (!follow || !told.combo) return;
    if (follow.done) {
      if (++this.since < STAYS) return;
      this.follow = new Follow(this.match.sheets[0], told.combo);
      this.performer = null;
      return this.tell({ at: 0, shows: false, won: false });
    }
    follow.see(a, b);
    // Shown wrong (somebody stood elsewhere): the hands are given back.
    if (told.shows && this.performer?.lost) {
      this.performer = null;
      return this.tell({ at: 0, shows: false });
    }
    if (!follow.done) return this.tell({ at: follow.at });
    this.since = 0;
    this.tell({ at: follow.at, won: !told.shows });
    if (!told.shows) this.won(told.combo.id);
  }
}
