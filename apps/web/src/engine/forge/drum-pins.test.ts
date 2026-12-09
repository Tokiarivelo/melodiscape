// 18-music-forge task 8.1.
import { describe, expect, it } from 'vitest';
import fc from 'fast-check';
import { compileDrumMelody, drumAngle, MAX_PINS, PLUCK_SEC, toothLift } from './drum-pins';

const beats = Array.from({ length: 240 }, (_, i) => i * 0.5);
const note = (time: number, midi: number, stem = 'vocals') => ({ time, midi, stem, duration: 0.3, velocity: 0.8 }) as never;

describe('drum pins (task 8.1)', () => {
  it('maps low notes to tooth 0, high notes to the last tooth, only from the Run stage', () => {
    const m = compileDrumMelody({ durationSec: 120, beats, notes: [note(5, 40), note(60, 48), note(61, 72)] }, 50, 10, 0.125);
    expect(m.plucks.map((p) => p.tooth)).toEqual([0, 9]);
  });

  it('places each pin where the spinning drum brings it to the comb on its note', () => {
    fc.assert(
      fc.property(fc.array(fc.tuple(fc.double({ min: 50, max: 119, noNaN: true }), fc.integer({ min: 40, max: 90 })), { minLength: 1, maxLength: 40 }), (raw) => {
        const notes = raw.map(([t, midi]) => note(t, midi));
        const m = compileDrumMelody({ durationSec: 120, beats, notes }, 50, 10, 0.125);
        expect(m.pins.length).toBeLessThanOrEqual(MAX_PINS);
        for (const pin of m.pins) {
          expect(pin.tooth).toBeGreaterThanOrEqual(0);
          expect(pin.tooth).toBeLessThan(10);
          expect(pin.angle).toBeGreaterThanOrEqual(0);
          expect(pin.angle).toBeLessThan(Math.PI * 2);
        }
        const first = m.plucks[0]!;
        const a = drumAngle(beats, first.time, 0.125) % (Math.PI * 2);
        expect(m.pins.some((p) => p.tooth === first.tooth && Math.abs(p.angle - a) < (Math.PI * 2) / 96 + 1e-9)).toBe(true);
      }),
    );
  });

  it('lifts a tooth on its pluck and lets it settle', () => {
    const m = compileDrumMelody({ durationSec: 120, beats, notes: [note(60, 60)] }, 50, 10, 0.125);
    const tooth = m.plucks[0]!.tooth;
    expect(toothLift(m, tooth, 59.9)).toBe(0);
    expect(toothLift(m, tooth, 60)).toBe(1);
    expect(toothLift(m, tooth, 60 + PLUCK_SEC + 1e-6)).toBe(0);
  });

  it('falls back to the other stem when there are no vocals', () => {
    const m = compileDrumMelody({ durationSec: 120, beats, notes: [note(60, 60, 'other'), note(61, 50, 'drums')] }, 50, 10, 0.125);
    expect(m.plucks).toHaveLength(1);
  });
});
