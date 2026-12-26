/**
 * The movement of a clock laid out as numbers: wheels that really mesh (same pitch, right distance, teeth in the gaps), so a turn given to the first
 * goes through all of them. Lengths are in heights of the thing made; the first wheel is under it. Pure.
 */

export type Metal = 'brass' | 'rose' | 'steel' | 'blued';

export interface WheelSpec {
  readonly teeth: number;
  /** Storey: wheels of one storey must not touch unless they mesh. */
  readonly level: number;
  readonly metal: Metal;
  readonly spokes: number;
}

export interface ArborSpec {
  readonly id: string;
  /** The arbor whose wheel drives this one, and the way from it, in degrees; null for the first. */
  readonly from: string | null;
  readonly toward: number;
  /** The wheel of this arbor that is driven, then the ones it carries. */
  readonly wheels: readonly WheelSpec[];
  /** Which wheel of the driver it meshes with. */
  readonly on: number;
}

export interface Wheel extends WheelSpec {
  readonly arbor: string;
  readonly x: number;
  readonly z: number;
  /** Pitch radius. */
  readonly radius: number;
  /** Turn for no turn of the first wheel, and turns for one turn of the first wheel. */
  readonly phase: number;
  readonly ratio: number;
}

/** Pitch radius of a tooth: a wheel of n teeth is n times this. */
export const TOOTH = 0.0046;
export const radiusOf = (teeth: number): number => teeth * TOOTH;

const w = (teeth: number, level: number, metal: Metal, spokes = 5): WheelSpec => ({ teeth, level, metal, spokes });

/** The movement on the stage: five trains that leave the great wheel. A place is left in front for the balance. */
export const MOVEMENT: readonly ArborSpec[] = [
  { id: 'great', from: null, toward: 0, on: 0, wheels: [w(96, 1, 'brass', 8)] },
  { id: 'a1', from: 'great', toward: 18, on: 0, wheels: [w(16, 1, 'steel', 0), w(72, 2, 'rose')] },
  { id: 'a2', from: 'a1', toward: -38, on: 1, wheels: [w(14, 2, 'steel', 0), w(56, 0, 'brass')] },
  { id: 'a3', from: 'a2', toward: 42, on: 1, wheels: [w(40, 0, 'steel', 4)] },
  { id: 'b1', from: 'great', toward: 92, on: 0, wheels: [w(48, 1, 'steel', 5)] },
  { id: 'b2', from: 'b1', toward: 58, on: 0, wheels: [w(18, 1, 'steel', 0), w(78, 0, 'brass', 6)] },
  { id: 'b3', from: 'b1', toward: 148, on: 0, wheels: [w(20, 1, 'steel', 0), w(52, 2, 'rose', 5)] },
  { id: 'c1', from: 'great', toward: 170, on: 0, wheels: [w(20, 1, 'steel', 0), w(84, 0, 'brass', 6)] },
  { id: 'c2', from: 'c1', toward: 140, on: 1, wheels: [w(16, 0, 'steel', 0), w(60, 2, 'brass', 5)] },
  { id: 'c3', from: 'c1', toward: 206, on: 1, wheels: [w(36, 0, 'blued', 4)] },
  { id: 'd1', from: 'great', toward: 238, on: 0, wheels: [w(40, 1, 'rose', 5)] },
  { id: 'd2', from: 'd1', toward: 262, on: 0, wheels: [w(14, 1, 'steel', 0), w(70, 2, 'brass', 5)] },
  { id: 'd3', from: 'd2', toward: 222, on: 1, wheels: [w(44, 2, 'steel', 4)] },
  { id: 'e1', from: 'great', toward: 304, on: 0, wheels: [w(16, 1, 'steel', 0), w(64, 0, 'rose', 5)] },
  { id: 'e2', from: 'e1', toward: 330, on: 1, wheels: [w(12, 0, 'steel', 0), w(30, 1, 'blued', 4)] },
  // The rest fills the plate, found by trying: wheels that mesh, touch nothing else, and let every arbor go down to the plate.
  { id: 'f1', from: 'c2', toward: 85, on: 1, wheels: [w(18, 2, 'steel', 0), w(74, 1, 'brass', 6)] },
  { id: 'f2', from: 'd3', toward: 112, on: 0, wheels: [w(18, 2, 'steel', 0), w(74, 0, 'rose', 6)] },
  { id: 'f3', from: 'd2', toward: 146, on: 1, wheels: [w(74, 2, 'steel', 6)] },
  { id: 'f4', from: 'a1', toward: 46, on: 0, wheels: [w(74, 1, 'brass', 6)] },
  { id: 'f5', from: 'e2', toward: 276, on: 0, wheels: [w(74, 0, 'steel', 6)] },
  { id: 'f6', from: 'f5', toward: 181, on: 0, wheels: [w(16, 0, 'steel', 0), w(70, 1, 'blued', 6)] },
  { id: 'f7', from: 'c3', toward: 145, on: 0, wheels: [w(18, 0, 'steel', 0), w(72, 1, 'brass', 6)] },
  { id: 'f8', from: 'd2', toward: 298, on: 1, wheels: [w(14, 2, 'steel', 0), w(70, 0, 'rose', 6)] },
  { id: 'f9', from: 'f1', toward: 41, on: 1, wheels: [w(16, 1, 'steel', 0), w(58, 0, 'steel', 6)] },
  { id: 'f10', from: 'f4', toward: 119, on: 0, wheels: [w(16, 1, 'steel', 0), w(62, 2, 'brass', 6)] },
  { id: 'f11', from: 'f9', toward: 37, on: 0, wheels: [w(62, 1, 'steel', 6)] },
  { id: 'f12', from: 'a2', toward: 0, on: 0, wheels: [w(64, 2, 'blued', 6)] },
  { id: 'f13', from: 'f10', toward: 97, on: 0, wheels: [w(58, 1, 'brass', 6)] },
  { id: 'f14', from: 'c2', toward: 138, on: 0, wheels: [w(44, 0, 'rose', 5)] },
  { id: 'f15', from: 'a3', toward: 97, on: 0, wheels: [w(54, 0, 'steel', 5)] },
  { id: 'f16', from: 'b2', toward: 303, on: 1, wheels: [w(48, 0, 'brass', 5)] },
  { id: 'f17', from: 'f2', toward: 140, on: 1, wheels: [w(16, 0, 'steel', 0), w(46, 1, 'steel', 5)] },
  { id: 'f18', from: 'a1', toward: 281, on: 1, wheels: [w(48, 2, 'blued', 5)] },
  { id: 'f19', from: 'f8', toward: 324, on: 1, wheels: [w(14, 0, 'steel', 0), w(44, 2, 'brass', 5)] },
  { id: 'f20', from: 'c3', toward: 208, on: 0, wheels: [w(34, 0, 'rose', 5)] },
  { id: 'f21', from: 'f14', toward: 234, on: 0, wheels: [w(36, 0, 'steel', 5)] },
  { id: 'f22', from: 'b2', toward: 249, on: 1, wheels: [w(34, 0, 'brass', 5)] },
  { id: 'f23', from: 'f12', toward: 292, on: 0, wheels: [w(14, 2, 'steel', 0), w(38, 0, 'steel', 5)] },
  { id: 'f24', from: 'f13', toward: 150, on: 0, wheels: [w(16, 1, 'steel', 0), w(38, 2, 'blued', 5)] },
  { id: 'f25', from: 'f1', toward: 330, on: 1, wheels: [w(36, 1, 'brass', 5)] },
  { id: 'f26', from: 'd1', toward: 151, on: 0, wheels: [w(36, 1, 'rose', 5)] },
  { id: 'f27', from: 'f4', toward: 357, on: 0, wheels: [w(26, 1, 'steel', 4)] },
  { id: 'f28', from: 'e1', toward: 82, on: 1, wheels: [w(34, 0, 'brass', 4)] },
  { id: 'f29', from: 'b3', toward: 281, on: 1, wheels: [w(28, 2, 'steel', 4)] },
  { id: 'f30', from: 'd3', toward: 325, on: 0, wheels: [w(30, 2, 'blued', 4)] },
  { id: 'f31', from: 'f23', toward: 86, on: 1, wheels: [w(18, 0, 'steel', 0), w(30, 1, 'brass', 4)] },
  { id: 'f32', from: 'd2', toward: 231, on: 0, wheels: [w(30, 1, 'rose', 4)] },
  { id: 'f33', from: 'f22', toward: 296, on: 0, wheels: [w(30, 0, 'steel', 4)] },
  { id: 'f34', from: 'f12', toward: 52, on: 0, wheels: [w(18, 2, 'steel', 0), w(28, 1, 'brass', 4)] },
  { id: 'f35', from: 'e2', toward: 28, on: 0, wheels: [w(28, 0, 'steel', 4)] },
  { id: 'f36', from: 'f10', toward: 15, on: 1, wheels: [w(34, 2, 'blued', 4)] },
  { id: 'f37', from: 'e1', toward: 184, on: 1, wheels: [w(30, 0, 'brass', 4)] },
];

const TAU = Math.PI * 2;

/** Angles are counted from +x towards -z, as three.js turns about the up axis. */
export function layMovement(arbors: readonly ArborSpec[] = MOVEMENT): Wheel[] {
  const laid = new Map<string, Wheel[]>();
  for (const arbor of arbors) {
    const [driven] = arbor.wheels;
    if (!driven) continue;
    const driver = arbor.from === null ? null : laid.get(arbor.from)?.[arbor.on];
    let place = { x: 0, z: 0, phase: 0, ratio: 1 };
    if (driver) {
      const way = (arbor.toward * Math.PI) / 180;
      const far = radiusOf(driver.teeth) + radiusOf(driven.teeth);
      // A tooth of the driver at `way` stands in a gap of the driven wheel, seen from the other side.
      const phase = way + Math.PI - Math.PI / driven.teeth + (driver.teeth / driven.teeth) * (way - driver.phase);
      place = { x: driver.x + Math.cos(way) * far, z: driver.z - Math.sin(way) * far, phase: phase % TAU, ratio: (-driver.ratio * driver.teeth) / driven.teeth };
    }
    laid.set(
      arbor.id,
      arbor.wheels.map((spec) => ({ ...spec, ...place, arbor: arbor.id, radius: radiusOf(spec.teeth) })),
    );
  }
  return [...laid.values()].flat();
}

/** Turn of a wheel, in radians, when the first has turned by `turn`. */
export const turnOf = (wheel: Wheel, turn: number): number => wheel.phase + wheel.ratio * turn;
