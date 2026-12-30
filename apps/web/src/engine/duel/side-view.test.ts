import { describe, expect, it } from 'vitest';
import { DUEL_FOV, sideView } from './side-view';

/** Half the width of what is seen on the line of the fight. */
const seen = (left: number, right: number, aspect: number): number => {
  const { eye, look } = sideView(left, right, aspect);
  return Math.hypot(eye[2] - look[2], eye[1] - look[1]) * Math.tan((DUEL_FOV * Math.PI) / 360) * aspect;
};

describe('the camera of a duel', () => {
  it('keeps both fighters whole on an upright telephone, a telephone on its side and a wide screen', () => {
    for (const aspect of [390 / 844, 844 / 390, 16 / 9, 1]) {
      for (const gap of [0.7, 1.1, 1.9]) expect(seen(-gap / 2, gap / 2, aspect)).toBeGreaterThanOrEqual(gap / 2 + 0.5);
    }
  });

  it('looks from the side at the middle of the two, and stays still when they come close', () => {
    expect(sideView(0, 1.2, 2).look[0]).toBe(0.6);
    expect(sideView(-0.35, 0.35, 2)).toEqual(sideView(-0.55, 0.55, 2));
  });
});
