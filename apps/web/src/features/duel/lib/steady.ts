import type { DuelState } from '@/engine/duel/types';

const LONG_AGO = 60;
/** Reduced motion: the picture does not shake, nothing flashes nor flies, no limb swings after a blow, the camera stays where it is. What was broken lies there at once. */
export const steady = (state: DuelState): DuelState => ({
  ...state,
  fighters: [{ ...state.fighters[0], jolt: null }, { ...state.fighters[1], jolt: null }],
  shake: { x: 0, y: 0 },
  spark: null,
  shot: null,
  ruins: state.ruins?.map((ruin) => ({ ...ruin, age: LONG_AGO })),
  heaps: state.heaps && [state.heaps[0].map(() => LONG_AGO), state.heaps[1].map(() => LONG_AGO)],
});
