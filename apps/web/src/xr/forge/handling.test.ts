// 18-music-forge task 12.3 (plan i47 § 3.4).
import fc from 'fast-check';
import { describe, expect, it } from 'vitest';
import { readHands, REAL_SIZE, scaleLimits, startHandling, stepHandling, STICK_DEADZONE, TURN_SPEED, type HandInput } from './handling';
import { tabletopPlacement, TABLETOP_SIZE } from './tabletop';

const hand = (x: number, y: number, z: number, squeeze = false, stickX = 0): HandInput => ({ position: [x, y, z], squeeze, stickX });
const limits = scaleLimits('build');

describe('tabletop handling', () => {
  it('scales from half the tabletop size up to real size (a walk-in house)', () => {
    const table = tabletopPlacement('build').scale;
    expect(limits.min).toBeCloseTo(table / 2, 6);
    expect(limits.max / table).toBeCloseTo(REAL_SIZE.build / TABLETOP_SIZE.build, 6);
    // a real music box is smaller than its tabletop model: never shrink below the table size at the top end
    const box = scaleLimits('assemble');
    expect(box.max).toBeCloseTo(tabletopPlacement('assemble').scale, 6);
  });

  it('grabs with one squeeze and follows the hand, keeping the offset', () => {
    let s = startHandling(tabletopPlacement('build'));
    const start = s.pose;
    s = stepHandling(s, [hand(0.2, 1, -0.3, true), null], 1 / 72, limits);
    expect(s.grab?.hand).toBe(0);
    expect(s.pose.x).toBeCloseTo(start.x, 6); // no jump on the first frame
    s = stepHandling(s, [hand(0.5, 1.2, -0.3, true), null], 1 / 72, limits);
    expect(s.pose.x).toBeCloseTo(start.x + 0.3, 6);
    expect(s.pose.y).toBeCloseTo(start.y + 0.2, 6);
    s = stepHandling(s, [hand(0.9, 1.2, -0.3, false), null], 1 / 72, limits);
    expect(s.grab).toBeNull();
    expect(s.pose.x).toBeCloseTo(start.x + 0.3, 6); // released where it was
  });

  it('turns with the thumbstick, ignoring rest noise', () => {
    let s = startHandling(tabletopPlacement('sculpt'));
    s = stepHandling(s, [hand(0, 1, 0, false, STICK_DEADZONE / 2)], 1, limits);
    expect(s.pose.yaw).toBe(0);
    s = stepHandling(s, [hand(0, 1, 0, false, 1)], 0.5, limits);
    expect(s.pose.yaw).toBeCloseTo(-TURN_SPEED * 0.5, 6);
  });

  it('scales with both hands by the change of their distance, within the limits', () => {
    let s = startHandling(tabletopPlacement('build'));
    const table = s.pose.scale;
    s = stepHandling(s, [hand(-0.1, 1, -0.4, true), hand(0.1, 1, -0.4, true)], 1 / 72, limits);
    expect(s.pinch?.distance).toBeCloseTo(0.2, 6);
    s = stepHandling(s, [hand(-0.2, 1, -0.4, true), hand(0.2, 1, -0.4, true)], 1 / 72, limits);
    expect(s.pose.scale).toBeCloseTo(table * 2, 6);
    s = stepHandling(s, [hand(-50, 1, -0.4, true), hand(50, 1, -0.4, true)], 1 / 72, limits);
    expect(s.pose.scale).toBeCloseTo(limits.max, 6);
    s = stepHandling(s, [hand(-0.001, 1, -0.4, true), hand(0.001, 1, -0.4, true)], 1 / 72, limits);
    expect(s.pose.scale).toBeCloseTo(limits.min, 6);
  });

  it('does not start a pinch with the hands together', () => {
    const s = stepHandling(startHandling(tabletopPlacement('build')), [hand(0, 1, 0, true), hand(0.01, 1, 0, true)], 1 / 72, limits);
    expect(s.pinch).toBeNull();
  });

  it('property: the scale always stays within its limits, and no input leaves a non-finite pose', () => {
    const input = fc.option(
      fc.record({
        position: fc.tuple(fc.double({ min: -5, max: 5, noNaN: true }), fc.double({ min: 0, max: 3, noNaN: true }), fc.double({ min: -5, max: 5, noNaN: true })),
        squeeze: fc.boolean(),
        stickX: fc.double({ min: -1, max: 1, noNaN: true }),
      }),
      { nil: null },
    );
    fc.assert(
      fc.property(fc.array(fc.tuple(input, input), { maxLength: 40 }), (frames) => {
        let s = startHandling(tabletopPlacement('build'));
        for (const hands of frames) {
          s = stepHandling(s, hands, 1 / 72, limits);
          expect(s.pose.scale).toBeGreaterThanOrEqual(limits.min - 1e-9);
          expect(s.pose.scale).toBeLessThanOrEqual(limits.max + 1e-9);
          expect([s.pose.x, s.pose.y, s.pose.z, s.pose.yaw].every(Number.isFinite)).toBe(true);
        }
      }),
    );
  });
});

describe('readHands', () => {
  it('reads grip position, squeeze and thumbstick x; a source without a pose is null', () => {
    const grip = {};
    const frame = { getPose: (space: unknown) => (space === grip ? { transform: { position: { x: 1, y: 2, z: 3 } } } : null) };
    const sources = [
      { gripSpace: grip, gamepad: { buttons: [{ pressed: false }, { pressed: true }], axes: [0, 0, -0.7, 0] } },
      { gripSpace: {}, gamepad: null },
      { gamepad: null },
    ];
    expect(readHands(frame as never, {}, sources)).toEqual([{ position: [1, 2, 3], squeeze: true, stickX: -0.7 }, null, null]);
  });
});
