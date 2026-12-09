/**
 * VR tabletop of the forge (spec 18 task 9.4, plan i47 § 3.4): in a headset the pedestal stands on a table at arm's
 * length and the object takes a real model size by family — a 35 cm figurine, a 60 cm dollhouse, a 50 cm machine.
 * Pure view state: the making itself (`forgeStateAt`) never knows about the scale.
 */
import { BUILD_FOOTPRINT } from './build-view';

export type ForgeFamilyKind = 'sculpt' | 'build' | 'assemble';

/** Real size of the finished object in the headset, metres: figurine height, house and machine footprint. */
export const TABLETOP_SIZE: Readonly<Record<ForgeFamilyKind, number>> = { sculpt: 0.35, build: 0.6, assemble: 0.5 };
/** Height of the pedestal top above the floor (a table), metres. */
export const TABLE_HEIGHT = 0.8;
/** Distance in front of the standing viewer (arm's length), metres. */
export const ARM_LENGTH = 0.55;

/** Size of the object in the desktop stage's units: the block is 1 high, builds fill `BUILD_FOOTPRINT`. */
export function desktopSize(family: ForgeFamilyKind, blockHeight: number): number {
  return family === 'sculpt' ? blockHeight : BUILD_FOOTPRINT;
}

export interface TabletopPlacement {
  /** Uniform scale of the stage root (pedestal and object). */
  readonly scale: number;
  /** Stage root position in the `local-floor` space: centre of the pedestal top. */
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

/** Where the stage root goes in a headset: scaled to the family's size, on a table, in front (−z is forward). */
export function tabletopPlacement(family: ForgeFamilyKind, blockHeight = 1): TabletopPlacement {
  const scale = TABLETOP_SIZE[family] / desktopSize(family, blockHeight);
  return { scale, x: 0, y: TABLE_HEIGHT, z: -ARM_LENGTH };
}

/** The desktop placement (no scale, at the origin), restored when the session ends. */
export const DESKTOP_PLACEMENT: TabletopPlacement = { scale: 1, x: 0, y: 0, z: 0 };
