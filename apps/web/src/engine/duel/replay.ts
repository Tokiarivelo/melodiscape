/** A match is its buttons. Kept as runs of the same ones, a match of three minutes is a few thousand letters. */
import { begin, step, type FightState, type Match } from './fight';
import { RULES_VERSION } from './rules';
import type { Pair } from './types';

export interface Kept {
  readonly rules: number;
  readonly length: number;
  readonly intro: number;
  /** `buttons.ticks` of each side, joined by commas, both in base 36. */
  readonly sides: Pair<string>;
}

export class Recorder {
  private readonly rows: Pair<[buttons: number, ticks: number][]> = [[], []];
  add(buttons: Pair<number>): void {
    this.rows.forEach((row, i) => {
      const last = row.at(-1);
      if (last && last[0] === buttons[i]) last[1]++;
      else row.push([buttons[i]!, 1]);
    });
  }
  keep({ length, intro }: Match): Kept {
    const [a, b] = this.rows.map((row) => row.map(([buttons, ticks]) => `${buttons.toString(36)}.${ticks.toString(36)}`).join(','));
    return { rules: RULES_VERSION, length, intro, sides: [a!, b!] };
  }
}

/** The buttons of each tick; null when they were kept by other rules, which would give another fight. */
export function rowsOf({ rules, sides }: Kept): Pair<number>[] | null {
  if (rules !== RULES_VERSION) return null;
  const [a, b] = sides.map((row) => row.split(',').flatMap((run) => {
    const [buttons, ticks] = run.split('.').map((n) => parseInt(n, 36));
    return Number.isFinite(buttons) && Number.isFinite(ticks) ? Array<number>(Math.min(ticks!, 60 * 1200)).fill(buttons!) : [];
  }));
  return a!.map((buttons, i) => [buttons, b![i] ?? 0]);
}
/** The whole match at once: its last state. */
export function replay(match: Match, rows: readonly Pair<number>[]): FightState {
  return rows.reduce((state, buttons) => step(match, state, buttons), begin(match));
}
