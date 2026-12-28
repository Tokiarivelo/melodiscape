/**
 * Several samples a pixel make a thin thing a line instead of a row of dots, and cost a third of the picture on a small graphics
 * card (GTX 960M: 73 → 104 ms) and nearly nothing on a strong one. So the machine is asked: a world that holds its pace gets
 * them; if it then loses it, they are taken back for good. Pure, fed with the time between two pictures.
 */
/** Pictures in one judgement: about two seconds. */
export const JUDGED = 120;
/** A picture is in time under this many milliseconds: 60 a second, with some play. */
export const IN_TIME_MS = 18;
/** Share of the pictures that must be in time. */
const HOLDS = 0.9;
/** A longer gap is a hidden tab, a load or a seek, not a slow picture. */
const PAUSE_MS = 250;

export class SmoothEdges {
  /** Are the samples wanted now? */
  on = false;
  private given = false;
  private lost = false;
  private readonly gaps: number[] = [];

  /** The time (ms) since the last picture. */
  frame(gapMs: number): boolean {
    if (this.lost || !(gapMs > 0) || gapMs > PAUSE_MS) return this.on;
    this.gaps.push(gapMs);
    if (this.gaps.length < JUDGED) return this.on;
    const holds = this.gaps.filter((g) => g <= IN_TIME_MS).length >= HOLDS * JUDGED;
    this.gaps.length = 0;
    if (holds && !this.given) this.on = this.given = true;
    else if (!holds && this.on) {
      this.on = false;
      this.lost = true;
    }
    return this.on;
  }
}
