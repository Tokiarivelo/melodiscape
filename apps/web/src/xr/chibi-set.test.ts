import { describe, expect, it } from 'vitest';
import { floatAt, readSet } from './chibi-set';

const TOLD = { name: 'ondin', haze: [0.1, 0.2, 0.3], lamps: { key: [1, 1, 1], rim: [2, 0, 0] }, drift: { kind: 'blow', colour: [1, 1, 1], count: 9999, speed: 0.3, size: 0.01, sway: 0.2, light: 1 } };

describe('chibi set', () => {
  it('reads the marks of a place and bounds what it asks for', () => {
    const told = readSet({ set: TOLD })!;
    expect(told.name).toBe('ondin');
    expect(told.drift?.count).toBe(200);
    // A lamp whose colour makes no sense keeps the colour of the studio.
    expect(told.lamps).toEqual({ key: [1, 1, 1] });
  });

  it('takes nothing from a file that is not a place, and no dots of an unknown kind', () => {
    expect(readSet({})).toBeNull();
    expect(readSet({ set: { name: 'x', haze: 'blue' } })).toBeNull();
    expect(readSet({ set: { ...TOLD, drift: { ...TOLD.drift, kind: 'explode' } } })?.drift).toBeNull();
  });

  it('brings a floating piece back where it was after its time', () => {
    expect(floatAt(0.1, 4, 1, 0)).toBeCloseTo(0.1);
    expect(floatAt(0.1, 4, 4.7, 0.3)).toBeCloseTo(floatAt(0.1, 4, 0.7, 0.3));
  });
});
