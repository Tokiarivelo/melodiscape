/**
 * The propellers of the aircraft of a town, as they stand in their models (`scripts/blender/build_aircraft.py`, `build_flyers.py`): metres of the file,
 * x forward, y up, z to the right. The blades are part of the model, so that a plane put down as an object is whole; in flight and from the
 * seat the drawing turns what lies in each disc (`xr/shapes/spin.ts`). Keep every number in step with the build scripts (a test reads the files).
 */
export interface Propeller {
  /** The foot of the spinner on its axis: the disc begins there. */
  readonly at: readonly [number, number, number];
  readonly r: number;
  /** Radians a second. A small engine turns fast, the great ones of an airship slowly; many blades turn slower, or a film would see them stand still. */
  readonly rate: number;
}

const pair = (x: number, y: number, z: number, r: number, rate: number): Propeller[] => [{ at: [x, y, -z], r, rate }, { at: [x, y, z], r, rate: -rate }];

/** Radians the nose of a tail-wheel plane points up in its file, where it stands on its wheels. In flight it is level. */
export const STANCE: Readonly<Record<string, number>> = { plane_biplane: 0.19347, plane_propliner: 0.1795 };

export const PROPELLERS: Readonly<Record<string, readonly Propeller[]>> = {
  plane_light: [{ at: [3.045, 1.24, 0], r: 0.98, rate: 41 }],
  plane_biplane: [{ at: [3.0225, 2.0165, 0], r: 1.28, rate: 29 }],
  plane_propliner: pair(4.3890, 2.7777, 2.85, 1.76, 25),
  plane_sea: pair(3.225, 3.77, 2.75, 1.28, 31),
  plane_cargo: [...pair(6.26, 4.43, 5, 2.05, 17), ...pair(5.71, 4.67, 10.1, 2.05, 17)],
  airship: pair(-0.425, 2.75, 3.2, 1.05, 23),
  airship_giant: [...pair(14.128, 6.2, 13.3, 2.9, 11), ...pair(-14.872, 6, 12.6, 2.9, 11)],
  airship_cargo: [...pair(23.2, 13, 22.514, 2.2, 13), ...pair(-24.8, 13, 23.123, 2.2, 13)],
  airship_blimp: pair(0.12, 1.95, 2.1, 0.88, 27),
};
