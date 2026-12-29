/**
 * How many pixels the world is drawn with, from what the device manages. As sharp as the screen while the pictures come fast enough, a little less when they do not, and only if
 * that helps: a device held up by something else than its pixels keeps its sharp picture. Outside XR; `performance.now()` only times pictures, it moves nothing.
 */
import { firstRatio, type DeviceGrade } from './device-grade';

/** Never softer than the page itself, but on a large screen (a picture of `enough` million pixels is then the least), never finer than the eye can tell on a small one. */
export const SHARPNESS = { least: 1, most: 2, enough: 1.3 } as const;
/** The page the world is drawn in: millions of its points matter as much as the ratio of the screen. */
export interface Stage {
  readonly screen: number;
  /** Width by height, in points of the page. */
  readonly points: number;
  readonly grade: DeviceGrade;
  /** What this device settled on the last time. */
  readonly last?: number | null;
}
const leastOf = (points: number): number => (points > 0 ? Math.min(SHARPNESS.least, Math.max(0.5, Math.sqrt((SHARPNESS.enough * 1e6) / points))) : SHARPNESS.least);
/** Milliseconds a picture: slower than `slow` asks for fewer pixels, faster than `fast` allows more. */
const PACE = { slow: 23, fast: 18.6, goal: 16.7 } as const;
/**
 * Pictures and milliseconds looked at before each decision, `fewest` when they are very slow: the middle one speaks for them, so a model that arrives does not count.
 * A longer gap (page hidden) starts again. It must stay well over the slowest pictures of a device in trouble: at 400 ms, a phone at 3 pictures a second was never helped.
 */
const WINDOW = { pictures: 30, ms: 900, fewest: 5, gap: 1500 } as const;
/** Windows in a row that must be fast before it dares more pixels, how many it waits after that went wrong (doubled each time), and how many when fewer pixels did not help. */
const CALM = { rise: 3, first: 8, most: 64, noHelp: 20 } as const;
/** What a lower step must win for the pixels to be what costs. */
const WORTH = 0.93;

export const sharpestOf = (devicePixelRatio: number): number => Math.min(SHARPNESS.most, Math.max(SHARPNESS.least, Number.isFinite(devicePixelRatio) ? devicePixelRatio : 1));
const round = (v: number): number => Math.round(v * 20) / 20;

export class Sharpness {
  private times: number[] = [];
  private last: number | null = null;
  private calm = 0;
  private wait: number = CALM.first;
  /** Windows during which it does not try the step above (or below, when fewer pixels did not help). */
  private noRise = 0;
  private noFall = 0;
  private tried: { readonly from: number; readonly ms: number; readonly up: boolean } | null = null;
  ratio: number;

  private readonly most: number;
  private readonly least: number;

  constructor({ screen, points, grade, last }: Stage) {
    this.most = sharpestOf(screen);
    this.least = leastOf(points);
    this.ratio = round(Math.min(this.most, Math.max(this.least, last ?? firstRatio(grade, points))));
  }

  /** As fine as this screen allows. */
  get sharpest(): boolean {
    return this.ratio >= this.most;
  }

  /** Another view of the world (from above, on foot, aboard): what costs is no longer the same, so what was learnt about the pixels is asked again. */
  again(): void {
    this.times = [];
    this.tried = null;
    this.noFall = 0;
  }

  /** After each picture; the new ratio when it changes, else `null`. */
  frame(nowMs: number): number | null {
    const gone = this.last === null ? 0 : nowMs - this.last;
    this.last = nowMs;
    if (gone <= 0 || gone > WINDOW.gap) {
      this.times = [];
      return null;
    }
    this.times.push(gone);
    if (this.times.length < WINDOW.pictures && (this.times.length < WINDOW.fewest || this.times.reduce((a, b) => a + b, 0) < WINDOW.ms * 2)) return null;
    if (this.times.reduce((a, b) => a + b, 0) < WINDOW.ms) return null;
    const ms = [...this.times].sort((a, b) => a - b)[this.times.length >> 1]!;
    this.times = [];
    const next = round(this.decide(ms));
    if (next === this.ratio) return null;
    this.ratio = next;
    return next;
  }

  private decide(ms: number): number {
    const { tried, ratio } = this;
    this.tried = null;
    this.noRise = Math.max(0, this.noRise - 1);
    this.noFall = Math.max(0, this.noFall - 1);
    if (tried?.up && ms > PACE.slow) { // too many: back, and not again for a while
      this.noRise = this.wait;
      this.wait = Math.min(CALM.most, this.wait * 2);
      return tried.from;
    }
    if (tried && !tried.up && ms > tried.ms * WORTH && ms > PACE.slow) { // no faster for being softer
      this.noFall = CALM.noHelp;
      return tried.from;
    }
    if (ms > PACE.slow) {
      this.calm = 0;
      if (this.noFall > 0 || ratio <= this.least) return ratio;
      const next = Math.max(this.least, ratio * Math.min(0.9, Math.max(0.72, Math.sqrt(PACE.goal / ms))));
      this.tried = { from: ratio, ms, up: false };
      return next;
    }
    this.calm = ms < PACE.fast ? this.calm + 1 : 0;
    if (this.calm < CALM.rise || this.noRise > 0 || ratio >= this.most) return ratio;
    this.calm = 0;
    this.tried = { from: ratio, ms, up: true };
    return Math.min(this.most, ratio * 1.15);
  }
}
