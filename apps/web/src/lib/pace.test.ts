import { describe, expect, it } from 'vitest';
import { pace } from './pace';

const row = (n: number, gap: number): number[] => Array(n).fill(gap);

describe('pace', () => {
  it('holds at 60 pictures a second with one late picture in a hundred, not with two', () => {
    expect(pace([...row(990, 16.7), ...row(10, 40)])).toMatchObject({ fps: 59.9, late: 1, holds: true });
    expect(pace([...row(980, 16.7), ...row(20, 40)])).toMatchObject({ late: 2, slowest: 40, holds: false });
  });

  it('does not hold when every picture is a little slow, nor without a picture', () => {
    expect(pace(row(1000, 20))).toMatchObject({ fps: 50, late: 0, holds: false });
    expect(pace([]).holds).toBe(false);
  });

  it('shows a phone that slows down as it grows hot', () => {
    expect(pace([...row(1800, 16.7), ...row(900, 33.4)]).slices).toEqual([59.9, 29.9]);
  });
});
