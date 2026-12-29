import fc from 'fast-check';
import { afterEach, describe, expect, it } from 'vitest';
import { detail, setDetail } from './detail';

describe('how far the levels of the models reach', () => {
  afterEach(() => setDetail(0, 50));

  it('stays as it is in a headset, whose picture is not that of the page', () => {
    setDetail(0, 72);
    expect(detail).toEqual({ value: 1, whole: 1, card: 1 });
  });

  it('comes nearer on a small or a soft picture, goes further on a fine one', () => {
    setDetail(747, 72); // a phone short of pixels
    expect(detail.value).toBeCloseTo(0.54, 1);
    setDetail(2160, 72); // 4K
    expect(detail.value).toBeGreaterThan(1.4);
  });

  it('brings all of it nearer on a weak device only, and never by more than two fifths', () => {
    setDetail(747, 72, true);
    expect(detail.whole).toBe(0.6);
    expect(detail.card).toBe(1);
    setDetail(747, 72, false);
    expect(detail.whole).toBe(1);
  });

  it('never brings nearer what is seen to change, and stays within its bounds', () => {
    fc.assert(fc.property(fc.integer({ min: 1, max: 9000 }), fc.integer({ min: 5, max: 120 }), (pixels, fov) => {
      setDetail(pixels, fov);
      expect(detail.value).toBeGreaterThanOrEqual(0.38);
      expect(detail.value).toBeLessThanOrEqual(2.1);
      expect(detail.whole).toBeGreaterThanOrEqual(1);
    }));
  });
});
