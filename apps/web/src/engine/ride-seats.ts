/**
 * The seats of the vehicles one can travel in: where the eye of the traveller is in each cabin (`scripts/blender/build_cabins.py`, `build_tour.py`), and
 * how a cabin sits in the craft of the fleet it belongs to. Metres, in the frame of the cabin: x forward, y up, z to the right.
 */
export type CabinKind = 'car' | 'train' | 'cable' | 'balloon' | 'heli' | 'plane' | 'boat' | 'sub' | 'bathy' | 'diver' | 'zeppelin' | 'saucer' | 'galleon';
export type SeatVec = readonly [number, number, number];

export const RIDE_EYES: Readonly<Record<CabinKind, SeatVec>> = {
  car: [-0.46, 1.1, -0.36],
  train: [2.8, 2.84, 0],
  cable: [-0.62, 1.5, 0.4],
  balloon: [-0.42, 1.68, 0.16],
  heli: [1.36, 1.86, 0.33],
  plane: [0.3, 1.87, -0.25],
  boat: [-0.62, 1.52, 0.44],
  sub: [3.98, 2.24, 0.37],
  bathy: [0.14, 2.92, 0.42],
  diver: [1.36, 2.44, 0.42],
  zeppelin: [2.74, 2.12, 0.44],
  saucer: [0.16, 3.16, 0.55],
  galleon: [-4.2, 4.52, 0.34],
};

/** The craft of the fleet one can board: its cabin, and the origin of the cabin from the middle of the craft's box (forward) and its lowest point (up). */
export const CRAFT_CABINS: Readonly<Record<string, { readonly cabin: CabinKind; readonly forward: number; readonly up: number; readonly length: number; readonly most: number }>> = {
  balloon_hot: { cabin: 'balloon', forward: 0, up: -0.04, length: 9, most: 2 },
  heli_city: { cabin: 'heli', forward: 1.9, up: -0.01, length: 10.6, most: 1 },
  plane_light: { cabin: 'plane', forward: 0.58, up: 0, length: 7.7, most: 1 },
  boat_speed: { cabin: 'boat', forward: 0.255, up: 0.42, length: 7.9, most: 1 },
};

/** Where a vehicle is: the origin of its cabin, in plate units, and the way it points. */
export interface CabinPlace {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** Unit heading on the ground plane. */
  readonly hx: number;
  readonly hz: number;
}

/** How a craft leans: nose up and to the right (radians), turning about a point of its cabin (the eye of the traveller, who stays where the seat is). */
export interface CabinLean {
  readonly pitch: number;
  readonly roll: number;
  readonly about: SeatVec;
}

/** A point of the cabin (its metres) in the town (plate units), `metre` = plate units in one of its metres. */
export function cabinPoint(place: CabinPlace, point: SeatVec, metre: number, lean?: CabinLean): { x: number; y: number; z: number } {
  let [f, u, r] = point;
  if (lean && (lean.pitch !== 0 || lean.roll !== 0)) {
    const [af, au, ar] = lean.about;
    const y = (u - au) * Math.cos(lean.roll) - (r - ar) * Math.sin(lean.roll);
    r = ar + (u - au) * Math.sin(lean.roll) + (r - ar) * Math.cos(lean.roll);
    const x = f - af;
    f = af + x * Math.cos(lean.pitch) - y * Math.sin(lean.pitch);
    u = au + x * Math.sin(lean.pitch) + y * Math.cos(lean.pitch);
  }
  return {
    x: place.x + (place.hx * f - place.hz * r) * metre,
    y: place.y + u * metre,
    z: place.z + (place.hz * f + place.hx * r) * metre,
  };
}
