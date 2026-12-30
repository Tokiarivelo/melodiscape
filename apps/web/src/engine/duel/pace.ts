/**
 * How many ticks to play before a picture. The fight goes at 60 a second whatever the screen does. On a screen of 60 a second each picture is exactly one tick: the small unevenness of a
 * clock never gives none, then two. Late, it catches up a little, then lets the rest go: a fight that jumps cannot be played.
 */
import { TICKS } from './rules';

const MOST = 5;
/** Around one tick, one tick. */
const NEAR = 0.9;

export class Pace {
  private last: number | null = null;
  private owed = 0;

  /** `now`: seconds of the clock; `speed`: 1, or less for a slow moment. */
  due(now: number, speed = 1): number {
    const gone = this.last === null ? 0 : Math.max(0, now - this.last);
    this.last = now;
    this.owed += gone * TICKS * speed;
    const ticks = Math.abs(this.owed - 1) < NEAR ? 1 : Math.max(0, Math.round(this.owed));
    this.owed = ticks > MOST ? 0 : this.owed - ticks;
    return Math.min(MOST, ticks);
  }

  /** After a pause: the time that went by does not count. */
  rest(): void {
    this.last = null;
    this.owed = 0;
  }
}
