/** What a row of pictures says of the pace: `gaps` are the milliseconds between two pictures. */
export const LATE_MS = 25;
/** 60 pictures a second, with the grain of the clock of a page. */
const GOAL_MS = 17.2;

const middle = (sorted: readonly number[]): number => sorted[sorted.length >> 1] ?? 0;
const tenth = (n: number): number => Math.round(n * 10) / 10;

export interface Pace {
  readonly pictures: number;
  readonly fps: number;
  /** In a hundred. */
  readonly late: number;
  readonly slowest: number;
  readonly slices: readonly number[];
  /** 60 pictures a second, no more than one in a hundred late. */
  readonly holds: boolean;
}

/** Median, share later than 25 ms, slowest in a hundred, and the median of each `slice` seconds: a phone that grows hot slows down there. */
export function pace(gaps: readonly number[], slice = 30): Pace {
  const sorted = [...gaps].sort((a, b) => a - b);
  const slices: number[] = [];
  let row: number[] = [];
  let spent = 0;
  for (const gap of gaps) {
    row.push(gap);
    spent += gap;
    if (spent >= slice * 1000) {
      slices.push(tenth(1000 / middle(row.sort((a, b) => a - b))));
      row = [];
      spent = 0;
    }
  }
  const late = gaps.filter((g) => g > LATE_MS).length;
  const median = middle(sorted);
  const share = gaps.length ? late / gaps.length : 1;
  return {
    pictures: gaps.length,
    fps: median ? tenth(1000 / median) : 0,
    late: Math.round(share * 10_000) / 100,
    slowest: tenth(sorted[Math.floor(sorted.length * 0.99)] ?? 0),
    slices,
    holds: gaps.length > 0 && median <= GOAL_MS && share <= 0.01,
  };
}
