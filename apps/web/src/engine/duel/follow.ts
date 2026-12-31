/** Follows a combo in the fight, blow by blow: to say that it is done, and to play it. */
import { COMBO_TIMES } from './combo-times';
import { facing, isStep, PRESSES, type Combo, type Step } from './combos';
import type { Body } from './fight';
import type { Sheet } from './sheet';

/** Is this step of a combo done, when the other one had taken `had` blows before it? */
export function reached(sheet: Sheet, step: Step, me: Readonly<Body>, foe: Readonly<Body>, had: number): boolean {
  if (isStep(step)) return me.act === step;
  // The ultimate is what a certain blow becomes when it touches.
  const blow = step === 'ultimate' ? undefined : (sheet.attacks as Readonly<Partial<Record<string, Sheet['attacks']['heavy']>>>)[step];
  const gives = step === 'ultimate' ? step : blow?.gives;
  if (gives) return me.act === gives && foe.combo > had;
  return me.act === step && me.touched === 1 && foe.combo === had + (blow?.strikes.length ?? 0);
}

export class Follow {
  /** Steps done. */
  at = 0;
  private had = 0;
  constructor(
    private readonly sheet: Sheet,
    readonly combo: Combo,
    at = 0,
    had = 0,
  ) {
    this.at = at;
    this.had = had;
  }
  get done(): boolean {
    return this.at >= this.combo.blows.length;
  }
  /** Looks at one tick. True when a step was just done. */
  see(me: Readonly<Body>, foe: Readonly<Body>): boolean {
    if (this.done) return false;
    const { blows } = this.combo;
    if (this.at > 0 && foe.combo < Math.max(this.had, 0)) this.at = this.had = 0;
    // Steps without a blow are lost as soon as the fighter stands again.
    else if (this.at > 0 && this.had === 0 && me.act === 'idle') this.at = 0;
    if (!reached(this.sheet, blows[this.at]!, me, foe, this.had)) return false;
    this.at++;
    this.had = foe.combo;
    return true;
  }
}

/** Presses this long are seen by any rule. */
const HELD = 3;
/** Ticks after which a step that did not come will not come. */
const LOST = 80;

/** Plays a combo: each button so many ticks after the step before it was done. */
export class Performer {
  private readonly follow: Follow;
  private readonly times: readonly number[];
  private readonly queue: number[] = [];
  private wait: number;
  private since = 0;
  lost = false;

  /** `at`: steps that are done already, when `foe` has taken `had` blows. */
  constructor(
    private readonly sheet: Sheet,
    readonly combo: Combo,
    at = 0,
    had = 0,
    times?: readonly number[],
  ) {
    this.follow = new Follow(sheet, combo, at, had);
    this.times = times ?? timesOf(sheet, combo) ?? combo.blows.map(() => 0);
    this.wait = this.times[at] ?? 0;
  }
  get at(): number {
    return this.follow.at;
  }
  /** Its first button was pressed. */
  get begun(): boolean {
    return this.wait < 0 || this.follow.at > 0;
  }
  get over(): boolean {
    return this.lost || this.follow.done;
  }
  /** The buttons of this tick, from what both are now. */
  play(me: Readonly<Body>, foe: Readonly<Body>): number {
    if (this.queue.length) return facing(this.queue.shift()!, me.face);
    if (this.over) return 0;
    const { at } = this.follow;
    if (this.wait < 0) {
      if (this.follow.see(me, foe)) {
        if (this.follow.done) return 0;
        this.wait = this.times[this.follow.at] ?? 0;
        this.since = 0;
      } else if (this.follow.at < at || ++this.since > LOST) {
        this.lost = true;
        return 0;
      } else return 0;
    }
    if (this.wait-- > 0) return 0;
    this.wait = -1;
    const presses = PRESSES[this.combo.blows[this.follow.at]!] ?? [0];
    this.queue.push(...presses.slice(0, -1), ...Array<number>(HELD).fill(presses.at(-1)!));
    return facing(this.queue.shift()!, me.face);
  }
}
export const timesOf = ({ style }: Pick<Sheet, 'style'>, { id }: Pick<Combo, 'id'>): readonly number[] | undefined => (COMBO_TIMES[style ?? 'water'] ?? {})[id]?.times;
