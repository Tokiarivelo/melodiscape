/** Where the camera of a duel stands. What must be seen is told as a frame (a place, a width, a height, the side it is seen from), so a shot is whole on an upright telephone as on a wide screen. Pure; lengths in heights of a fighter, angles in degrees. */
export interface SideView {
  readonly eye: readonly [number, number, number];
  readonly look: readonly [number, number, number];
}

export interface Frame {
  /** The middle of what is seen: along the line of the fight, above the floor. */
  readonly x: number;
  readonly y: number;
  /** What must fit in it. */
  readonly wide: number;
  readonly tall: number;
  /** Round the middle, towards the right; 0 looks from the side of the fight. */
  readonly round: number;
  /** Above the level of the middle; under nothing, from below. */
  readonly pitch: number;
  /** The middle is put beside the middle of the picture: share of its half, whatever its width; over nothing, it stands on the left. */
  readonly aside?: number;
}

/** Degrees of the picture from top to bottom. */
export const DUEL_FOV = 30;
/** What is kept beside each fighter (an arm, a weapon) and above and below them. */
const BESIDE = 0.52;
const ABOVE = 1.56;
/** Fighters that come close do not pull the camera in: it would never be still. */
const LEAST_GAP = 1.2;
/** The highest head that is seen without moving; over it the picture goes up, and back a little. */
const TOP = 1.32;
const HEAD = 1.08;
/** How high the eye goes for each step back: the sets were drawn from low down. */
const RISE = 0.055;
const EYE = 0.5;
const LOOK = 0.6;
/** The eye never goes into the ground; far away (an upright telephone) the waves and the stones of a set are higher than that. */
const LOWEST = 0.14;
const NEAR_GROUND = 4;
const CLIMBS = 0.17;
const DEG = Math.PI / 180;
const HALF = Math.tan((DUEL_FOV * DEG) / 2);

const to = (from: number, end: number, share: number): number => from + (end - from) * share;
const farOf = ({ wide, tall }: Pick<Frame, 'wide' | 'tall'>, aspect: number): number => Math.max(tall, wide / Math.max(0.2, aspect)) / (2 * HALF);

/** `aspect`: width of the picture for a height of 1. `base`: what is seen when no shot is asked, of which `share` says how much is left behind. */
export function framed(base: SideView, frame: Frame, share: number, aspect: number): SideView {
  const { eye, look } = base;
  const wide = eye[2] - look[2];
  const far = to(wide, farOf(frame, aspect), share);
  const round = to(Math.atan2(eye[0] - look[0], wide), frame.round * DEG, share);
  const pitch = to(Math.atan2(eye[1] - look[1], wide), frame.pitch * DEG, share);
  const [x, y] = [to(look[0], frame.x + (frame.aside ?? 0) * far * HALF * aspect, share), to(look[1], frame.y, share)];
  return { eye: [x + far * Math.sin(round) * Math.cos(pitch), Math.max(LOWEST + CLIMBS * Math.max(0, far - NEAR_GROUND), y + far * Math.sin(pitch)), far * Math.cos(round) * Math.cos(pitch)], look: [x, y, 0] };
}

/** Both fighters, whole. `left` and `right`: where they stand on the line; `high`: feet of the higher one above the floor. */
export function sideView(left: number, right: number, aspect: number, high = 0): SideView {
  const over = Math.max(0, high + HEAD - TOP);
  const far = farOf({ wide: Math.max(LEAST_GAP, right - left) + 2 * BESIDE, tall: ABOVE + over }, aspect);
  const middle = (left + right) / 2;
  return { eye: [middle, EYE + RISE * far + 0.4 * over, far], look: [middle, LOOK + 0.5 * over, 0] };
}
