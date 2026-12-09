// 18-music-forge task 9.4.
import fc from 'fast-check';
import { describe, expect, it } from 'vitest';
import { BUILD_FOOTPRINT } from './build-view';
import { ARM_LENGTH, TABLE_HEIGHT, TABLETOP_SIZE, tabletopPlacement } from './tabletop';

describe('tabletop placement', () => {
  it('gives each family its real model size on a table in front', () => {
    expect(tabletopPlacement('sculpt').scale).toBeCloseTo(0.35);
    expect(tabletopPlacement('build').scale * BUILD_FOOTPRINT).toBeCloseTo(0.6);
    expect(tabletopPlacement('assemble').scale * BUILD_FOOTPRINT).toBeCloseTo(0.5);
    const p = tabletopPlacement('build');
    expect([p.x, p.y, p.z]).toEqual([0, TABLE_HEIGHT, -ARM_LENGTH]);
  });

  it('keeps the figurine 35 cm whatever the block height', () => {
    fc.assert(
      fc.property(fc.double({ min: 0.1, max: 10, noNaN: true }), (h) => {
        expect(tabletopPlacement('sculpt', h).scale * h).toBeCloseTo(TABLETOP_SIZE.sculpt);
      }),
    );
  });
});
