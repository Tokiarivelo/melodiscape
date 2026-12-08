import { describe, expect, it } from 'vitest';
import { HORIZON_BUDGET, HORIZON_LOW_KINDS, HORIZON_LOW_SHARE, horizonCount, horizonKindShown } from './horizon-view';

describe('horizon at the render tiers', () => {
  it('draws every placement at high and a fixed share of them at low', () => {
    const per = HORIZON_BUDGET.instances / 4;
    expect(horizonCount(per, 'high')).toBe(per);
    expect(horizonCount(per, 'low')).toBe(Math.ceil(per * HORIZON_LOW_SHARE));
    expect(horizonCount(per, 'low')).toBeGreaterThan(0);
  });

  it('draws every kind at high and only the first ones at low (one draw call each)', () => {
    const kinds = [0, 1, 2];
    expect(kinds.filter((k) => horizonKindShown(k, 'high'))).toEqual(kinds);
    expect(kinds.filter((k) => horizonKindShown(k, 'low'))).toHaveLength(HORIZON_LOW_KINDS);
    expect(horizonKindShown(0, 'low')).toBe(true);
  });
});
