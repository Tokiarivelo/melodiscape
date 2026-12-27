/**
 * The vehicles as seen from their seats (`scripts/blender/build_cabins.py`, `build_tour.py`): which file, where the eye is, what moves, and how the
 * light of day comes in. Keep every number in step with the build script. Metres in the frame of the model as exported:
 * x forward, y up, z to the right of the traveller.
 */
import { RIDE_EYES, type CabinKind, type FlyerKind } from '@/engine/ride-seats';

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

/** The aircraft whose own file is also what one sees from the seat; their propellers turn in their drawing (`shapes/spin.ts`).
 * The room is 5 cm larger than the true one: a wall that lies on its limit would be half in the sun, in stripes. */
const FLYERS: Readonly<Record<FlyerKind, CabinSpec>> = {
  biplane: {
    file: 'plane_biplane',
    eye: RIDE_EYES.biplane,
    gaze: 11,
    parts: [],
    needles: [],
    room: { min: [-1.96, 0.7, -0.47], max: [0.86, 1.75, 0.47], band: [1.6, 9], step: 0, post: 0, top: true, ends: false },
    shade: 0.85,
    glow: 0.1,
  },
  glider: {
    file: 'plane_glider',
    eye: RIDE_EYES.glider,
    gaze: 6,
    parts: [],
    needles: [],
    room: { min: [0.04, 0.25, -0.41], max: [2.96, 0.89, 0.41], band: [0.8, 9], step: 0, post: 0, top: true, ends: false },
    shade: 0.88,
    glow: 0.08,
  },
  seaplane: {
    file: 'plane_sea',
    eye: RIDE_EYES.seaplane,
    gaze: 6,
    parts: [],
    needles: [],
    room: { min: [-3.06, 2.08, -0.87], max: [5.81, 3.65, 0.87], band: [2.78, 3.33], step: 0.92, post: 0.26, top: false, ends: true },
    shade: 0.66,
    glow: 0.4,
  },
  propliner: {
    file: 'plane_propliner',
    eye: RIDE_EYES.propliner,
    gaze: 6,
    parts: [],
    needles: [],
    room: { min: [-6.66, 1.05, -1.21], max: [5.46, 4.55, 1.21], band: [2.3, 3.75], step: 1.06, post: 0.3, top: false, ends: true },
    shade: 0.64,
    glow: 0.45,
  },
  freighter: {
    file: 'plane_cargo',
    eye: RIDE_EYES.freighter,
    gaze: 7,
    parts: [],
    needles: [],
    room: { min: [9, 2.3, -1.95], max: [12.61, 4.8, 1.95], band: [3.32, 4], step: 0.8, post: 0.06, top: false, ends: true },
    shade: 0.68,
    glow: 0.45,
  },
  jet: {
    file: 'plane_jet',
    eye: RIDE_EYES.jet,
    gaze: 7,
    parts: [],
    needles: [],
    room: { min: [4.6, 1.1, -0.95], max: [6.81, 2.7, 0.95], band: [2.06, 2.55], step: 0, post: 0, top: false, ends: true },
    shade: 0.68,
    glow: 0.4,
  },
  airship: {
    file: 'airship',
    eye: RIDE_EYES.airship,
    gaze: 7,
    parts: [],
    needles: [],
    room: { min: [-3.56, 1.15, -1.13], max: [5.56, 2.97, 1.13], band: [1.86, 2.66], step: 1.2, post: 0.1, top: false, ends: true },
    shade: 0.7,
    glow: 0.5,
  },
  blimp: {
    file: 'airship_blimp',
    eye: RIDE_EYES.blimp,
    gaze: 7,
    parts: [],
    needles: [],
    room: { min: [-1.26, 1.05, -0.95], max: [4.66, 2.95, 0.95], band: [1.78, 2.62], step: 0.88, post: 0.08, top: false, ends: true },
    shade: 0.7,
    glow: 0.5,
  },
  giant: {
    file: 'airship_giant',
    eye: RIDE_EYES.giant,
    gaze: 7,
    parts: [],
    needles: [],
    room: { min: [28.44, 1.17, -1.41], max: [37.96, 3.41, 1.41], band: [2.05, 3.05], step: 1.08, post: 0.1, top: false, ends: true },
    shade: 0.68,
    glow: 0.5,
  },
  lifter: {
    file: 'airship_cargo',
    eye: RIDE_EYES.lifter,
    gaze: 7,
    parts: [],
    needles: [],
    room: { min: [12.24, 1.75, -4.05], max: [21.36, 3.87, 4.05], band: [2.62, 3.7], step: 1.75, post: 0.25, top: false, ends: true },
    shade: 0.72,
    glow: 0.5,
  },
};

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
  ...FLYERS,
};
