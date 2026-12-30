import { describe, expect, it } from 'vitest';
import { FightRatio } from './fight-ratio';

const phone = { screen: 3, points: 820 * 360, grade: 'weak' } as const;
const exchange = (ratio: FightRatio, shown: number, late: number): number | null => {
  for (let i = 0; i < shown; i++) ratio.frame(i < late ? 33 : 16.7);
  return ratio.rest();
};

describe('the pixels of a duel', () => {
  it('stays as it is while the exchanges hold, even with one late picture in a hundred', () => {
    const ratio = new FightRatio(phone);
    const first = ratio.ratio;
    expect(first).toBeGreaterThanOrEqual(1);
    expect(first).toBeLessThanOrEqual(2);
    for (let i = 0; i < 20; i++) expect(exchange(ratio, 200, 2)).toBeNull();
    expect(ratio.ratio).toBe(first);
  });

  it('falls after a heavy exchange, by steps, never under the page and never up again', () => {
    const ratio = new FightRatio({ ...phone, last: 2 });
    let before = ratio.ratio;
    for (let i = 0; i < 12; i++) {
      const next = exchange(ratio, 200, 40);
      if (next !== null) expect(next).toBeLessThan(before);
      before = ratio.ratio;
    }
    expect(before).toBe(1);
    expect(exchange(ratio, 400, 0)).toBeNull();
    expect(ratio.ratio).toBe(1);
  });

  it('does not judge a few pictures, and keeps them for the next exchange', () => {
    const ratio = new FightRatio({ ...phone, last: 2 });
    expect(exchange(ratio, 30, 5)).toBeNull();
    expect(exchange(ratio, 30, 0)).toBeLessThan(2);
  });
});
