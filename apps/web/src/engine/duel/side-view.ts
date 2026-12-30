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
/** The highest head that is seen without moving; over it the picture goes up, and back a little. */
const TOP = 1.45;
const HEAD = 1.08;
/** How high the eye goes for each step back: the sets were drawn from low down. */
const RISE = 0.055;
const EYE = 0.5;
const LOOK = 0.62;

/** Nearer to one of them, lower and a little from its front, by a share of the way. */
export function closer({ eye, look }: SideView, x: number, share: number): SideView {
  const to = (from: number, end: number): number => from + (end - from) * share;
  const far = 0.58 * eye[2];
  return { eye: [to(eye[0], x + 0.12 * far * Math.sign(look[0] - x || 1)), to(eye[1], EYE + 0.02), to(eye[2], far)], look: [to(look[0], x), to(look[1], LOOK + 0.06), 0] };
}

/** `left` and `right`: where they stand on the line; `aspect`: width of the picture for a height of 1; `high`: feet of the higher one above the floor. */
export function sideView(left: number, right: number, aspect: number, high = 0): SideView {
  const half = Math.tan((DUEL_FOV * Math.PI) / 360);
  const wide = Math.max(LEAST_GAP, right - left) + 2 * BESIDE;
  const over = Math.max(0, high + HEAD - TOP);
  const far = Math.max((ABOVE + 0.4 * over) / (2 * half), wide / (2 * half * Math.max(0.2, aspect)));
  const middle = (left + right) / 2;
  return { eye: [middle, EYE + RISE * far + 0.5 * over, far], look: [middle, LOOK + 0.7 * over, 0] };
}
