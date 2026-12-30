/** The camera of a duel: from the side, both fighters always whole in the picture, on an upright telephone as on a wide screen. Pure; lengths in heights of a fighter. */
export interface SideView {
  readonly eye: readonly [number, number, number];
  readonly look: readonly [number, number, number];
}

/** Degrees of the picture from top to bottom. */
export const DUEL_FOV = 30;
/** What is kept beside each fighter (an arm, a weapon) and above and below them. */
const BESIDE = 0.55;
const ABOVE = 1.75;
/** Fighters that come close do not pull the camera in: it would never be still. */
const LEAST_GAP = 1.5;
/** How high the eye goes for each step back: the sets were drawn from low down. */
const RISE = 0.055;
const EYE = 0.5;
const LOOK = 0.62;

/** `left` and `right`: where they stand on the line; `aspect`: width of the picture for a height of 1. */
export function sideView(left: number, right: number, aspect: number): SideView {
  const half = Math.tan((DUEL_FOV * Math.PI) / 360);
  const wide = Math.max(LEAST_GAP, right - left) + 2 * BESIDE;
  const far = Math.max(ABOVE / (2 * half), wide / (2 * half * Math.max(0.2, aspect)));
  const middle = (left + right) / 2;
  return { eye: [middle, EYE + RISE * far, far], look: [middle, LOOK, 0] };
}
