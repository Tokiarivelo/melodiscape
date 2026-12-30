/**
 * How many pixels a duel is drawn with. A world has one pace; a duel does not: two fighters on guard cost little, an ultimate covers the screen with light. So what a device manages is told by
 * the pictures that came late in an exchange, not by the middle one; it changes between two exchanges only, and only down: going up again on guard would make the next ultimate late.
 */
import { firstRatio, type DeviceGrade } from '../device-grade';
import { sharpestOf } from '../sharpness';

/** Milliseconds: a picture that took longer missed its turn at 60 a second. */
export const LATE_MS = 25;
const RULE = {
  /** Share of late pictures an exchange may have. */
  allowed: 0.01,
  /** Fewer pictures than this say nothing. */
  fewest: 40,
  /** What it falls to, and the least: softer than the page itself is ugly, and by then the pixels are not what costs. */
  fall: 0.85,
  least: 1,
} as const;
const round = (v: number): number => Math.round(v * 20) / 20;

export class FightRatio {
  private shown = 0;
  private late = 0;
  ratio: number;

  constructor({ screen, points, grade, last }: { readonly screen: number; readonly points: number; readonly grade: DeviceGrade; readonly last?: number | null }) {
    const most = sharpestOf(screen);
    this.ratio = round(Math.min(most, Math.max(RULE.least, last ?? firstRatio(grade, points))));
  }

  /** After each picture of an exchange: the milliseconds it took. */
  frame(ms: number): void {
    this.shown++;
    if (ms > LATE_MS) this.late++;
  }

  /** Both are on guard: the new ratio when the exchange that ends was too heavy, else `null`. */
  rest(): number | null {
    const { shown, late } = this;
    if (shown < RULE.fewest) return null;
    this.shown = this.late = 0;
    if (late / shown <= RULE.allowed || this.ratio <= RULE.least) return null;
    this.ratio = Math.max(RULE.least, round(this.ratio * RULE.fall));
    return this.ratio;
  }
}
