/**
 * Keeps an animated figure smooth on a slow device: when the frames stay late for a while, one thing is given up at a time,
 * the sharpest pixels first, then the cinema mode, then the shadows. Never given back during the visit: a picture that changes back and forth is worse.
 */
export type QualityStep = 'pixels' | 'cinema' | 'shadows';

const ORDER: readonly QualityStep[] = ['pixels', 'cinema', 'shadows'];
/** Below 34 frames a second. */
const LATE_S = 1 / 34;
const WINDOW = 45;
/** A longer gap is a hidden tab or a file being read, not a slow picture. */
const PAUSE_S = 0.4;

export class FrameBudget {
  private frames = 0;
  private spent = 0;
  private given = 0;

  /** Adds the time of a frame; answers what to give up now, or null. */
  add(seconds: number): QualityStep | null {
    if (seconds > PAUSE_S || this.given >= ORDER.length) return null;
    this.frames += 1;
    this.spent += seconds;
    if (this.frames < WINDOW) return null;
    const late = this.spent / this.frames > LATE_S;
    this.frames = 0;
    this.spent = 0;
    return late ? ORDER[this.given++]! : null;
  }
}
