/**
 * Handling the forge tabletop in a headset (spec 18 task 12.3, plan i47 § 3.4): squeeze one hand to grab the stage and
 * move it, push a thumbstick sideways to turn it, squeeze both hands and pull them apart to scale it from the tabletop
 * size up to real size. Pure state: the stage reads the controllers each frame and applies the pose; the making
 * (`forgeStateAt`) never knows about it.
 */
import { desktopSize, TABLETOP_SIZE, type ForgeFamilyKind, type TabletopPlacement } from './tabletop';

export type Vec3 = readonly [number, number, number];

/** One controller this frame: grip position in the `local-floor` space, squeeze held, thumbstick x (−1..1). */
export interface HandInput {
  readonly position: Vec3;
  readonly squeeze: boolean;
  readonly stickX: number;
}

export interface StagePose {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** Turn about the vertical axis, radians. */
  readonly yaw: number;
  readonly scale: number;
}

export interface HandlingState {
  readonly pose: StagePose;
  /** The hand holding the stage and the stage's offset from it, while one squeeze is held. */
  readonly grab: { readonly hand: number; readonly offset: Vec3 } | null;
  /** Hand distance and scale when the two-hand squeeze began. */
  readonly pinch: { readonly distance: number; readonly scale: number } | null;
}

/** Real size of the finished object, metres: a life-size figure, a walk-in house, a real music box. */
export const REAL_SIZE: Readonly<Record<ForgeFamilyKind, number>> = { sculpt: 1.8, build: 8, assemble: 0.3 };
/** Turn speed at full thumbstick, radians a second. */
export const TURN_SPEED = 1.6;
/** Thumbstick values below this are rest noise. */
export const STICK_DEADZONE = 0.2;
/** The smallest stage is this share of the tabletop size. */
export const MIN_SHARE = 0.5;
/** Hands closer than this (metres) do not start a pinch: the ratio would jump. */
const MIN_PINCH = 0.05;

/** Scale bounds of the stage root for a family: half the tabletop size up to real size (whichever is larger). */
export function scaleLimits(family: ForgeFamilyKind, blockHeight = 1): { min: number; max: number } {
  const unit = desktopSize(family, blockHeight);
  const table = TABLETOP_SIZE[family] / unit;
  return { min: table * MIN_SHARE, max: Math.max(table, REAL_SIZE[family] / unit) };
}

export function startHandling(placement: TabletopPlacement): HandlingState {
  return { pose: { x: placement.x, y: placement.y, z: placement.z, yaw: 0, scale: placement.scale }, grab: null, pinch: null };
}

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));
const distance = (a: Vec3, b: Vec3) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

/** One frame of handling: `hands` are the controllers seen this frame (missing ones are `null`), `dt` in seconds. */
export function stepHandling(
  state: HandlingState,
  hands: readonly (HandInput | null)[],
  dt: number,
  limits: { min: number; max: number },
): HandlingState {
  let { pose } = state;
  const held = hands.flatMap((h, i) => (h?.squeeze ? [i] : []));

  // Turn: the strongest stick wins, outside the dead zone.
  const stick = hands.reduce((best, h) => (h && Math.abs(h.stickX) > Math.abs(best) ? h.stickX : best), 0);
  if (Math.abs(stick) > STICK_DEADZONE) pose = { ...pose, yaw: pose.yaw - stick * TURN_SPEED * Math.max(0, dt) };

  // Two hands: scale by how far apart they are now against when the pinch began; the stage stays where it is.
  if (held.length >= 2) {
    const a = hands[held[0]!]!.position;
    const b = hands[held[1]!]!.position;
    const d = distance(a, b);
    const pinch = state.pinch ?? (d >= MIN_PINCH ? { distance: d, scale: pose.scale } : null);
    if (pinch) pose = { ...pose, scale: clamp(pinch.scale * (d / pinch.distance), limits.min, limits.max) };
    return { pose, grab: null, pinch };
  }

  // One hand: the stage follows it, keeping the offset it had when the squeeze began.
  if (held.length === 1) {
    const hand = held[0]!;
    const p = hands[hand]!.position;
    const grab =
      state.grab && state.grab.hand === hand
        ? state.grab
        : { hand, offset: [pose.x - p[0], pose.y - p[1], pose.z - p[2]] as Vec3 };
    pose = { ...pose, x: p[0] + grab.offset[0], y: p[1] + grab.offset[1], z: p[2] + grab.offset[2] };
    return { pose, grab, pinch: null };
  }

  return { pose, grab: null, pinch: null };
}

/** What `readHands` needs of an XR input source and frame (structural, so tests pass plain objects). */
export interface InputSourceLike {
  readonly gripSpace?: unknown;
  readonly gamepad?: { readonly buttons: readonly { readonly pressed: boolean }[]; readonly axes: readonly number[] } | null;
}
export interface FrameLike {
  getPose(space: never, base: never): { readonly transform: { readonly position: { x: number; y: number; z: number } } } | null | undefined;
}

/**
 * The controllers of this frame as hand inputs, in input-source order: grip position in `base`, squeeze (xr-standard
 * button 1), thumbstick x (axis 2). A source with no grip or no pose this frame is `null`.
 */
export function readHands(frame: FrameLike, base: unknown, sources: Iterable<InputSourceLike>): (HandInput | null)[] {
  const out: (HandInput | null)[] = [];
  for (const source of sources) {
    const pose = source.gripSpace ? frame.getPose(source.gripSpace as never, base as never) : null;
    if (!pose) {
      out.push(null);
      continue;
    }
    const p = pose.transform.position;
    const pad = source.gamepad;
    out.push({ position: [p.x, p.y, p.z], squeeze: pad?.buttons[1]?.pressed ?? false, stickX: pad?.axes[2] ?? 0 });
  }
  return out;
}
