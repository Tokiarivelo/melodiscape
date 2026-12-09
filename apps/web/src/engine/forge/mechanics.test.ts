// 18-music-forge task 8.2.
import { describe, expect, it } from 'vitest';
import fc from 'fast-check';
import { compileGrowth, growthAt, guideLine, SUSTAIN_SEC } from './mechanics';
import { musicBox } from './music-box';

const note = (time: number, duration: number) => ({ time, duration, midi: 60, stem: 'other', velocity: 0.8 }) as never;

describe('cable growth (task 8.2)', () => {
  it('grows from 0 to 1 over its stage, monotone, whatever the notes', () => {
    fc.assert(
      fc.property(
        fc.array(fc.tuple(fc.double({ min: 0, max: 40, noNaN: true }), fc.double({ min: 0.05, max: 4, noNaN: true })), { maxLength: 30 }),
        fc.array(fc.double({ min: -5, max: 45, noNaN: true }), { minLength: 2, maxLength: 20 }),
        (raw, times) => {
          const curve = compileGrowth({ durationSec: 40, beats: [], notes: raw.map(([t, d]) => note(t, d)) }, 10, 30);
          expect(growthAt(curve, 10)).toBe(0);
          expect(growthAt(curve, 30)).toBe(1);
          const sorted = [...times].sort((a, b) => a - b);
          for (let i = 1; i < sorted.length; i++) {
            expect(growthAt(curve, sorted[i]!)).toBeGreaterThanOrEqual(growthAt(curve, sorted[i - 1]!) - 1e-12);
          }
        },
      ),
    );
  });

  it('grows faster while a note is held', () => {
    const curve = compileGrowth({ durationSec: 40, beats: [], notes: [note(10, 10)] }, 10, 30);
    expect(SUSTAIN_SEC).toBeLessThan(10);
    expect(growthAt(curve, 20)).toBeGreaterThan(0.7);
  });
});

describe('guide lines (task 8.2)', () => {
  const part = musicBox().parts.find((p) => p.id === 'wall_left')!;
  it('joins the exploded place to the final place until docked', () => {
    const line = guideLine(part, { dx: -1.3, dy: 0.2, dz: 0, visible: true }, 0);
    expect(line?.to).toEqual(part.position);
    expect(line?.from.x).toBeCloseTo(part.position.x - 1.3);
    expect(guideLine(part, { dx: -1.3, dy: 0.2, dz: 0, visible: true }, 1)).toBeNull();
    expect(guideLine(part, { dx: 0, dy: 0, dz: 0, visible: true }, 0.5)).toBeNull();
    expect(guideLine(part, { dx: 1, dy: 0, dz: 0, visible: false }, 0)).toBeNull();
  });
});
