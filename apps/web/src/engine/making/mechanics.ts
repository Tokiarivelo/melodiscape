/**
 * A road vehicle built the way a workshop builds it, pure: the engine on its stand, the gearbox, the frame on its yellow stands, axles and brakes, the
 * wheels, the cabin, then the body panel by panel. The running gear is a file of its own (`scripts/blender/mech_kit.py`), in the frame of the vehicle's
 * model; the pieces of that model are told apart here by where they are. Metres: x toward the nose, y up, z toward the right side.
 */
import type { ForgeStageSpec } from '../forge/types';
import type { MatterName } from './assembly';

export const ROAD_CHAPTERS: readonly ForgeStageSpec[] = [
  { id: 'engine', weight: 0.19, channel: 'light' },
  { id: 'gearbox', weight: 0.07, channel: 'heavy' },
  { id: 'chassis', weight: 0.11, channel: 'light' },
  { id: 'axles', weight: 0.17, channel: 'light' },
  { id: 'wheels', weight: 0.06, channel: 'heavy' },
  { id: 'cabin', weight: 0.1, channel: 'light' },
  { id: 'body', weight: 0.18, channel: 'light' },
  { id: 'windows', weight: 0.06, channel: 'detail' },
  { id: 'lights', weight: 0.06, channel: 'bar' },
];
const [ENGINE, GEARBOX, FRAME, AXLES, WHEELS, CABIN, BODY, WINDOWS, LIGHTS] = [0, 1, 2, 3, 4, 5, 6, 7, 8] as const;

export interface RoadVehicle {
  /** Its running gear, in `public/making`. */
  readonly gear: string;
  /** Radius of a wheel, and where its axles are along the vehicle. */
  readonly r: number;
  readonly axles: readonly number[];
  /** On a frame that its own model draws too: a lorry. */
  readonly framed?: boolean;
}

const SALOON: RoadVehicle = { gear: 'mech_saloon', r: 0.335, axles: [1.48, -1.32] };
const VAN: RoadVehicle = { gear: 'mech_van', r: 0.35, axles: [1.87, -1.7] };
/** Road vehicles; what floats, flies, rolls on rails or hangs from a rope is in `machines.ts`. */
export const ROAD_VEHICLES: Readonly<Record<string, RoadVehicle>> = {
  car_sedan: SALOON,
  cab_taxi: SALOON,
  car_police: SALOON,
  car: { gear: 'mech_hatch', r: 0.325, axles: [1.3, -1.33] },
  car_city: { gear: 'mech_city', r: 0.295, axles: [1.14, -1.16] },
  car_suv: { gear: 'mech_suv', r: 0.365, axles: [1.4, -1.29] },
  van_ambulance: VAN,
  van_delivery: VAN,
  lorry_box: { gear: 'mech_lorry', r: 0.49, axles: [2.8, -1.95], framed: true },
  fire_engine: { gear: 'mech_fire', r: 0.49, axles: [2.72, -1.75], framed: true },
  bus_city: { gear: 'mech_bus', r: 0.48, axles: [3.28, -2.62] },
  bus_double: { gear: 'mech_double', r: 0.48, axles: [2.83, -1.6] },
};

type Three = readonly [number, number, number];

/** How a piece comes and goes. */
export interface Way {
  /** From where it comes, in metres. */
  readonly from: Three;
  /** Turns it makes on the way: a screw going in. */
  readonly spin: number;
  /** The axis it turns round once the engine runs. */
  readonly runs: 'x' | 'y' | 'z' | null;
  /** A stand: it goes away when the wheels are on (`wheels`), or when the engine is in its frame (`frame`). */
  readonly until: 'wheels' | 'frame' | null;
}

export interface Step {
  readonly chapter: number;
  readonly order: number;
  readonly way: Way;
}

const FROM: readonly Three[] = [
  [0, 0.85, 0],
  [1.0, 0.12, 0],
  [-1.0, 0.12, 0],
  // The file is told in the axes of the modeller: its left is -z here.
  [0, 0.12, -1.0],
  [0, 0.12, 1.0],
  [0.25, -0.1, 0.95],
  [0, 0, 1.3],
  [0, 0.5, 0.9],
];

/** Reads `_step`, written by `mech_kit.py`. */
export function stepOf(code: number): Step {
  const chapter = Math.floor(code / 10000);
  const rest = code - chapter * 10000;
  const from = rest & 7;
  const screw = (rest & 8) !== 0;
  const [x, y, z] = FROM[from]!;
  const near = screw ? 0.4 : 1;
  return {
    chapter,
    order: rest >> 6,
    way: { from: [x * near, y * near, z * near], spin: screw ? 5 : 0, runs: ([null, 'x', 'z', 'y'] as const)[(rest >> 4) & 3]!, until: from === 6 ? 'wheels' : from === 7 ? 'frame' : null },
  };
}

/** A piece of the vehicle's own model. */
export interface Found {
  readonly matter: MatterName;
  readonly min: Three;
  readonly max: Three;
  /** Something of the body is above it. */
  readonly covered: boolean;
}

export interface Whole {
  /** With its mirrors, its wings, its masts. */
  readonly min: Three;
  readonly max: Three;
  /** From the middle to the side of the body, without its mirrors. */
  readonly flank: number;
}

export interface Place {
  readonly chapter: number;
  /** Pieces with the same name come as one. */
  readonly with: string | null;
  /** Small comes first. */
  readonly order: number;
  /** It turns round this axis with the engine: the propeller of a model. */
  readonly runs?: 'x' | 'z';
}

const GLOW: ReadonlySet<MatterName> = new Set(['lamp', 'glow']);
const SEATS: ReadonlySet<MatterName> = new Set(['cloth', 'leather', 'screen']);
const SKIN: ReadonlySet<MatterName> = new Set(['paint', 'livery']);
const JOINTS: ReadonlySet<MatterName> = new Set(['rubber', 'plain']);

/** The trade a piece of the model belongs to: its wheel, its cabin, its panel. */
export function placeOf(piece: Found, vehicle: RoadVehicle, whole: Whole): Place {
  const { matter, min, max } = piece;
  const { r } = vehicle;
  const size = [max[0] - min[0], max[1] - min[1], max[2] - min[2]] as const;
  const at = [(min[0] + max[0]) / 2, (min[1] + max[1]) / 2, (min[2] + max[2]) / 2] as const;
  const half = whole.flank;
  const long = whole.max[0] - whole.min[0];
  const high = whole.max[1] - whole.min[1];
  const big = Math.hypot(...size);
  const fromNose = whole.max[0] - at[0];
  const nearEnd = Math.min(fromNose, long - fromNose) < 0.13 * Math.min(long, 5);

  const axle = vehicle.axles.findIndex((x) => min[0] > x - 1.3 * r && max[0] < x + 1.3 * r && Math.abs(at[0] - x) < 0.75 * r);
  if (axle >= 0 && !SKIN.has(matter) && max[1] < 2.5 * r && min[2] * max[2] > 0 && size[2] < 0.75 && Math.min(-min[2], max[2], Math.abs(at[2])) <= half && Math.abs(at[2]) > 0.5 * half)
    return isLiner(size, r) ? { chapter: BODY, with: null, order: -90 } : { chapter: WHEELS, with: `wheel ${axle} ${at[2] > 0}`, order: axle * 2 + (at[2] > 0 ? 1 : 0) };
  if (GLOW.has(matter)) return { chapter: LIGHTS, with: null, order: fromNose };
  const covered = piece.covered && !nearEnd;
  if (matter === 'glass') return big < 0.62 && nearEnd ? { chapter: LIGHTS, with: null, order: fromNose } : { chapter: WINDOWS, with: null, order: fromNose };
  if (matter === 'cast' && big < 3 && max[1] < 2.4 * r) return { chapter: AXLES, with: null, order: 1000 + fromNose };
  if (vehicle.framed && matter === 'steel' && !nearEnd && Math.max(-min[2], max[2]) < 0.75 * half && max[1] < 2.4 * r) return { chapter: FRAME, with: null, order: 1000 + fromNose };
  const shell = size[0] > 0.3 * long && size[2] > 1.4 * half && size[1] > 0.4 * high;
  if (shell) return { chapter: BODY, with: null, order: -80 };
  const inside = covered && Math.max(-min[2], max[2]) < 0.86 * half && !SKIN.has(matter);
  if ((SEATS.has(matter) && piece.covered) || inside) return { chapter: CABIN, with: null, order: -big };
  if (JOINTS.has(matter) && at[1] > 0.5 * high && size[1] > 0.12 && big > 0.3) return { chapter: WINDOWS, with: null, order: fromNose };
  // The black shells over the wheels, then the shell of the body, then what is hung on it, the largest first; what is small (a handle, a letter) comes with the end of the chapter.
  return { chapter: BODY, with: null, order: -big - (SKIN.has(matter) && big > 0.6 ? 20 : 0) };
}

/** The black shell over a wheel is wider than the wheel. */
const isLiner = (size: Three, r: number): boolean => size[0] > 2.04 * r && size[1] < 1.6 * r;

/** From where a piece of the model comes, in metres. */
export function wayOf(place: Place, piece: Pick<Found, 'min' | 'max'>, whole: Whole): Way {
  const at = [0, 1, 2].map((k) => (piece.min[k]! + piece.max[k]!) / 2) as [number, number, number];
  const size = [0, 1, 2].map((k) => piece.max[k]! - piece.min[k]!) as [number, number, number];
  const [long, high, wide] = [whole.max[0] - whole.min[0], whole.max[1] - whole.min[1], whole.max[2] - whole.min[2]];
  const middle = (whole.max[0] + whole.min[0]) / 2;
  const still = { spin: 0, runs: null, until: null } as const;
  const side = Math.sign(at[2]) || 1;
  if (place.chapter === WHEELS) return { ...still, from: [0, 0.05, 1.2 * side] };
  if (place.chapter === CABIN) return { ...still, from: [0, 0.6 + 0.5 * high, 0] };
  // The shell comes down on the whole, straight and level.
  if (size[0] > 0.45 * long && size[2] > 0.6 * wide) return { ...still, from: [0, 0.75 * high + 0.5, 0] };
  const out = Math.abs(at[2]) / (wide / 2);
  const along = (at[0] - middle) / (long / 2);
  if (out > 0.62 && Math.abs(along) < 0.8) return { ...still, from: [0.1 * along, 0.12, 1.15 * side] };
  if (Math.abs(along) > 0.8) return { ...still, from: [1.15 * Math.sign(along), 0.15, 0] };
  return { ...still, from: [0.3 * along, 0.9, 0] };
}

/** Where a piece goes when the finished vehicle opens like the drawing of a manual: gear below, cabin over it, the body above, its panels apart. */
export function apartOf(chapter: number, at: Three, whole: Whole, heart: Three): Three {
  const high = whole.max[1] - whole.min[1];
  const middle = (whole.max[0] + whole.min[0]) / 2;
  const [x, y, z] = at;
  if (chapter <= GEARBOX) return [(x - heart[0]) * 0.75, 0.1 + (y - heart[1]) * 0.8, (z - heart[2]) * 0.9];
  if (chapter <= AXLES) return [0, (y - 0.3) * 0.12, z * 0.28];
  if (chapter === WHEELS) return [0, 0, Math.sign(z) * 0.62];
  if (chapter === CABIN) return [0, 0.34 * high + 0.12, 0];
  return [(x - middle) * 0.24, 0.72 * high + 0.42 + (y - 0.5 * high) * 0.22, z * 0.5];
}

/** The camera round a vehicle while it is built, in degrees from the side seen last (`share`: how much of the making is done): the engine from three
 * quarters in front, the axles from three quarters behind, the body from in front again. Never along its nose for long: nothing is told from there. */
export const roundAt = (share: number): number => 65 * Math.cos(2.5 * Math.PI * Math.min(1, share));

/** Turns a second of the engine and of what it drives. */
export const RUNS = 0.9;
/** Seconds a stand takes to go. */
export const LEAVES_S = 1.1;
export { AXLES, BODY, CABIN, ENGINE, FRAME, GEARBOX, LIGHTS, WHEELS, WINDOWS };
