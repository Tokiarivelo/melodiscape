import { describe, expect, it } from 'vitest';
import { HORIZON_BUDGET, HORIZON_LOW_SHARE, horizonCount } from './horizon-view';

describe('horizon at the render tiers', () => {
  it('draws every placement at high and a fixed share of them at low', () => {
    const per = HORIZON_BUDGET.instances / 4;
    expect(horizonCount(per, 'high')).toBe(per);
    expect(horizonCount(per, 'low')).toBe(Math.ceil(per * HORIZON_LOW_SHARE));
    expect(horizonCount(per, 'low')).toBeGreaterThan(0);
  });
});
