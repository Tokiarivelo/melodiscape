/**
 * The vehicles as seen from their seats (`scripts/blender/build_cabins.py`, `build_tour.py`): which file, where the eye is, what moves, and how the
 * light of day comes in. Keep every number in step with the build script. Metres in the frame of the model as exported:
 * x forward, y up, z to the right of the traveller.
 */
import { RIDE_EYES, type CabinKind } from '@/engine/ride-seats';

export type { CabinKind };

type V3 = readonly [number, number, number];

export interface CabinPart {
  readonly file: string;
  /** Its own origin in the vehicle. */
  readonly at: V3;
  /** Degrees it leans back (round z), before it turns round its own x. */
  readonly lean: number;
  readonly turns: 'wheel' | 'rotor' | 'propeller';
}

/** The needle of a dial: middle of the dial, radius, and the angles (degrees clockwise from the top) at rest and at the end of the scale. */
export interface CabinNeedle {
  readonly at: V3;
  readonly r: number;
  readonly lean: number;
  readonly from: number;
  readonly to: number;
  readonly shows: 'speed' | 'engine';
}

export interface CabinSpec {
  readonly file: string;
  /** The eye of the traveller. */
  readonly eye: V3;
  /** Where the eye looks at rest, degrees below the horizon: a little of the dashboard is in the picture. */
  readonly gaze: number;
  readonly parts: readonly CabinPart[];
  readonly needles: readonly CabinNeedle[];
  /**
   * The hollow inside, for the sun: its corners, the band of the side windows (from, to), the step of their posts along x and half the
   * width of a post, whether the sun comes through the top and through the two ends.
   */
  readonly room: { readonly min: V3; readonly max: V3; readonly band: readonly [number, number]; readonly step: number; readonly post: number; readonly top: boolean; readonly ends: boolean };
  /** Share of the light of the sky that reaches the inside. */
  readonly shade: number;
  /** Warm light of its own after dusk (0..1). */
  readonly glow: number;
  /** Above this height cloth is thin: the sun shows through it (the envelope of a balloon). */
  readonly thin?: number;
  /** The middle of a burner. */
  readonly fire?: V3;
  /** Drawn in every view (the open roadster stands for the street car), else only from its seat. */
  readonly always?: boolean;
}

export const RIDE_CABINS: Readonly<Record<CabinKind, CabinSpec>> = {
  car: {
    file: 'ride_car',
    eye: RIDE_EYES.car,
    gaze: 5,
    parts: [{ file: 'ride_wheel', at: [0.055, 0.835, -0.36], lean: 24, turns: 'wheel' }],
    needles: [
      { at: [0.343, 0.787, -0.275], r: 0.062, lean: 0, from: -128, to: 128, shows: 'speed' },
      { at: [0.343, 0.787, -0.445], r: 0.062, lean: 0, from: -128, to: 128, shows: 'engine' },
    ],
    room: { min: [-0.96, 0.2, -0.8], max: [0.33, 0.9, 0.8], band: [0.835, 9], step: 0, post: 0, top: true, ends: false },
    shade: 0.8,
    glow: 0.25,
    always: true,
  },
  train: {
    file: 'ride_train',
    eye: RIDE_EYES.train,
    gaze: 5,
    parts: [],
    needles: [],
    room: { min: [-5.9, 1.3, -1.47], max: [5.74, 3.56, 1.47], band: [1.98, 2.98], step: 2, post: 0.16, top: false, ends: true },
    shade: 0.62,
    glow: 0.75,
  },
  cable: {
    file: 'ride_cable',
    eye: RIDE_EYES.cable,
    gaze: 6,
    parts: [],
    needles: [],
    room: { min: [-1.2, 0.02, -0.98], max: [1.2, 2.06, 0.98], band: [0.62, 1.9], step: 0, post: 0, top: false, ends: true },
    shade: 0.72,
    glow: 0.45,
  },
  balloon: {
    file: 'ride_balloon',
    eye: RIDE_EYES.balloon,
    gaze: 8,
    parts: [],
    needles: [],
    room: { min: [-0.82, 0.05, -0.62], max: [0.82, 1.15, 0.62], band: [1.1, 9], step: 0, post: 0, top: true, ends: false },
    shade: 0.85,
    glow: 0.12,
    thin: 4.4,
    fire: [0, 2.95, 0],
  },
  heli: {
    file: 'ride_heli',
    eye: RIDE_EYES.heli,
    gaze: 9,
    parts: [{ file: 'heli_rotor', at: [0.15, 3.36, 0], lean: 0, turns: 'rotor' }],
    needles: [],
    room: { min: [-0.55, 0.9, -0.82], max: [3.4, 2.3, 0.82], band: [1.1, 2.12], step: 1.15, post: 0.05, top: false, ends: true },
    shade: 0.7,
    glow: 0.3,
  },
  plane: {
    file: 'ride_plane',
    eye: RIDE_EYES.plane,
    gaze: 6,
    parts: [{ file: 'ride_propeller', at: [3.06, 1.24, 0], lean: 0, turns: 'propeller' }],
    needles: [],
    room: { min: [-1.1, 0.95, -0.58], max: [1.4, 2.08, 0.58], band: [1.48, 2.01], step: 0.95, post: 0.05, top: false, ends: true },
    shade: 0.66,
    glow: 0.3,
  },
  boat: {
    file: 'ride_boat',
    eye: RIDE_EYES.boat,
    gaze: 6,
    parts: [{ file: 'ride_wheel', at: [0.0, 1.1, 0.44], lean: 32, turns: 'wheel' }],
    needles: [],
    room: { min: [-2.8, 0.28, -0.95], max: [0.62, 0.92, 0.95], band: [0.86, 9], step: 0, post: 0, top: true, ends: false },
    shade: 0.85,
    glow: 0.15,
    always: true,
  },
  sub: {
    file: 'tour_sub',
    eye: RIDE_EYES.sub,
    gaze: 8,
    parts: [],
    needles: [],
    room: { min: [-4.42, 1, -1.16], max: [5.4, 3.16, 1.16], band: [1.74, 2.46], step: 1.15, post: 0.22, top: false, ends: true },
    shade: 0.66,
    glow: 0.7,
  },
  bathy: {
    file: 'tour_bathy',
    eye: RIDE_EYES.bathy,
    gaze: 8,
    parts: [],
    needles: [],
    room: { min: [-1.88, 1.7, -1.88], max: [1.88, 4.8, 1.88], band: [2.6, 3.3], step: 4, post: 1.4, top: false, ends: true },
    shade: 0.62,
    glow: 0.7,
  },
  diver: {
    file: 'tour_diver',
    eye: RIDE_EYES.diver,
    gaze: 10,
    parts: [],
    needles: [],
    room: { min: [0.95, 1.27, -1.05], max: [2.6, 3.2, 1.05], band: [1.3, 3.2], step: 0, post: 0, top: true, ends: false },
    shade: 0.85,
    glow: 0.4,
  },
  zeppelin: {
    file: 'tour_zeppelin',
    eye: RIDE_EYES.zeppelin,
    gaze: 8,
    parts: ([-5.95, 5.95] as const).map((z) => ({ file: 'tour_propeller', at: [-0.2, 6.6, z], lean: 0, turns: 'propeller' })),
    needles: [],
    room: { min: [-3.9, 0.86, -1.15], max: [4.7, 3.02, 1.15], band: [1.55, 2.62], step: 1.15, post: 0.085, top: false, ends: true },
    shade: 0.7,
    glow: 0.5,
  },
  saucer: {
    file: 'tour_saucer',
    eye: RIDE_EYES.saucer,
    gaze: 8,
    parts: [],
    needles: [],
    room: { min: [-2, 1.7, -2], max: [2, 2.9, 2], band: [2.88, 9], step: 0, post: 0, top: true, ends: false },
    shade: 0.8,
    glow: 0.35,
  },
  galleon: {
    file: 'tour_galleon',
    eye: RIDE_EYES.galleon,
    gaze: 8,
    parts: [{ file: 'tour_propeller', at: [-7.25, 2.02, 0], lean: 0, turns: 'propeller' }],
    needles: [],
    room: { min: [-6.4, 2.9, -1.8], max: [5.2, 3.6, 1.8], band: [3.5, 9], step: 0, post: 0, top: true, ends: false },
    shade: 0.88,
    glow: 0.3,
  },
};
