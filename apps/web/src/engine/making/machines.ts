/**
 * How the other machines are built, pure: ships and aircraft from their engine, the metro from its wheels, the cable car from its grip. Each
 * trade says its chapters, where a piece of the finished model belongs, how it comes, and what the camera must see. Their inside is a file of its own
 * (`scripts/blender/build_machines.py`), as for the road vehicles of `mechanics.ts`, which are one trade among the others here.
 */
import type { ForgeStageSpec } from '../forge/types';
import type { MatterName } from './assembly';
import { apartOf, AXLES, BODY, CABIN, FRAME, GEARBOX, placeOf, ROAD_CHAPTERS, ROAD_VEHICLES, roundAt, wayOf, WHEELS, type Found, type Place, type RoadVehicle, type Way, type Whole } from './mechanics';

type Three = readonly [number, number, number];

export interface Trade {
  readonly chapters: readonly ForgeStageSpec[];
  /** Chapters the camera looks at from near: the engine on its stand. Those that follow each other are seen together. */
  readonly near: readonly number[];
  /** What is seen of the whole during the work: the pieces of the chapters up to this one. */
  readonly bare: number;
  /** From this one on all of it is seen: the masts, the rotor. */
  readonly tall?: number;
  /** Air left round it while it has no skin. */
  readonly air: number;
  /** Stands go at the end of these: those of the engine, those of all the rest. */
  readonly leaves: { readonly frame: number; readonly wheels: number };
  /** The engine is tried at the end of the first; what comes from the chapter `with` on turns at the end of the last. */
  readonly starts: { readonly alone: number; readonly with: number; readonly driven: number };
  /** The light is set for the skin from here on. */
  readonly skin: number;
  /** Chapters whose large pieces take their time. */
  readonly slow: readonly number[];
  readonly place: (piece: Found, whole: Whole) => Place;
  readonly way: (place: Place, piece: Pick<Found, 'min' | 'max'>, whole: Whole) => Way;
  readonly apart: (chapter: number, at: Three, whole: Whole, heart: Three) => Three;
  /** The camera round it, in degrees. */
  readonly round: (share: number) => number;
}

export interface Machine {
  /** Its inside, in `public/making`. */
  readonly gear: string;
  readonly trade: Trade;
  /** Its skin comes in sheets this large, in metres. */
  readonly sheet?: number;
}

const stage = (id: string, weight: number, channel: ForgeStageSpec['channel']): ForgeStageSpec => ({ id, weight, channel });
const long = (w: Whole): number => w.max[0] - w.min[0];
const high = (w: Whole): number => w.max[1] - w.min[1];
const sizeOf = (p: Pick<Found, 'min' | 'max'>): Three => [p.max[0] - p.min[0], p.max[1] - p.min[1], p.max[2] - p.min[2]];
const middleOf = (p: Pick<Found, 'min' | 'max'>): Three => [(p.min[0] + p.max[0]) / 2, (p.min[1] + p.max[1]) / 2, (p.min[2] + p.max[2]) / 2];
const inside = (p: Pick<Found, 'min' | 'max'>, min: Three, max: Three): boolean => [0, 1, 2].every((k) => p.min[k]! >= min[k]! && p.max[k]! <= max[k]!);
const SEATS: ReadonlySet<MatterName> = new Set(['cloth', 'leather', 'screen']);
const LAMPS: ReadonlySet<MatterName> = new Set(['lamp', 'glow']);
const SKIN: ReadonlySet<MatterName> = new Set(['paint', 'livery']);

/** Metres a piece flies, for a thing of this size. */
const reach = (w: Whole): number => 0.2 * Math.max(high(w), 0.55 * long(w), 0.35 * (w.max[2] - w.min[2])) + 0.25;

/** A sheet of the skin comes from the side it belongs to, a wide piece from above. */
function outward(piece: Pick<Found, 'min' | 'max'>, whole: Whole): Way {
  const at = middleOf(piece);
  const size = sizeOf(piece);
  const far = reach(whole);
  const [mx, my] = [(whole.min[0] + whole.max[0]) / 2, whole.min[1] + 0.3 * high(whole)];
  const still = { spin: 0, runs: null, until: null } as const;
  const out: Three = [(at[0] - mx) / long(whole), (at[1] - my) / Math.max(high(whole), 0.4 * long(whole)), at[2] / Math.max(0.5, whole.max[2])];
  if (Math.abs(at[2]) < 0.12 * size[2]) return { ...still, from: [0.3 * far * out[0], far, 0] };
  const n = Math.max(1e-3, Math.hypot(0.4 * out[0], out[1], out[2]));
  return { ...still, from: [(0.4 * far * out[0]) / n, (far * out[1]) / n, (far * out[2]) / n] };
}

/** All opens round its middle, each chapter a storey: what drives it stays, what covers it goes. */
const storeys =
  (lift: readonly number[], out: readonly [number, number, number]) =>
  (chapter: number, at: Three, whole: Whole): Three => {
    const [mx, my] = [(whole.min[0] + whole.max[0]) / 2, whole.min[1] + 0.35 * high(whole)];
    const up = lift[Math.min(chapter, lift.length - 1)]!;
    const k = 0.35 + up;
    return [(at[0] - mx) * out[0] * k, reach(whole) * 1.5 * up + (at[1] - my) * out[1] * k, at[2] * out[2] * k];
  };

/** Never along its nose, and never from far behind for long. */
const slowly = (wide: number) => (share: number): number => wide * Math.cos(2.5 * Math.PI * Math.min(1, share));

const road = (vehicle: RoadVehicle): Trade => ({
  chapters: ROAD_CHAPTERS,
  near: [0, GEARBOX],
  bare: WHEELS,
  air: 0.8,
  leaves: { frame: FRAME, wheels: WHEELS },
  starts: { alone: GEARBOX, with: AXLES, driven: AXLES },
  skin: BODY,
  slow: [CABIN, BODY],
  place: (piece, whole) => placeOf(piece, vehicle, whole),
  way: wayOf,
  apart: apartOf,
  round: roundAt,
});

// -- ships ----------------------------------------------------------------------------------------------------------------
/** `deck`: the height of the deck amidships; `mast`: what stands higher is rigged, what is under it is built; `cargo`: from stern to bow, what is loaded. */
const ship = ({ deck, sheer, mast, cargo, outboard }: { deck: number; sheer: number; mast: number; cargo?: readonly [number, number]; outboard?: number }): Trade => {
  const opened = storeys([0.12, -0.2, 0, -0.12, 0.05, 0.42, 0.66, 0.95, 1], [0.12, 0.2, 1.5]);
  const [ENGINE, FRAMES, SHAFT, HULL, DECK, HOUSE, FITTING, LIGHTS] = [0, 2, 3, 4, 5, 6, 7, 8];
  return {
    chapters: [stage('engine', 0.16, 'light'), stage('keel', 0.06, 'heavy'), stage('frames', 0.15, 'light'), stage('shaft', 0.08, 'light'), stage('hull', 0.17, 'light'), stage('deck', 0.08, 'heavy'), stage('house', 0.12, 'light'), stage('fitting', 0.13, 'light'), stage('lights', 0.05, 'bar')],
    near: [ENGINE],
    bare: HULL,
    air: 0.95,
    tall: HOUSE,
    leaves: { frame: FRAMES, wheels: DECK },
    starts: { alone: ENGINE, with: SHAFT, driven: HULL },
    skin: HULL,
    slow: [HULL, HOUSE],
    place: (piece, whole) => {
      const { matter, min, max } = piece;
      const size = sizeOf(piece);
      const at = middleOf(piece);
      const big = Math.hypot(...size);
      const aft = at[0] - whole.min[0];
      const L = long(whole);
      if (LAMPS.has(matter)) return { chapter: LIGHTS, with: null, order: at[1] };
      if (outboard !== undefined && max[0] < outboard) return { chapter: HOUSE, with: null, order: 100 };
      if (cargo && min[0] > cargo[0] && max[0] < cargo[1] && min[1] > deck - 0.3 && size[1] < 6) return { chapter: FITTING, with: null, order: Math.floor(at[1] / 2.6) * 1000 + aft };
      // The skin: from the bottom up, each strake from the stern to the bow.
      const edge = sheer + 0.4 * Math.max(0, Math.abs(at[0] / (L / 2)) - 0.3) * (sheer + 1);
      // A sheet with a name or a fender on it may be more of steel than of paint.
      const sheet = SKIN.has(matter) || (size[0] > 0.08 * L && size[1] > 0.3 * sheer && min[1] < 0.6 * sheer && Math.max(-min[2], max[2]) > 0.4 * whole.flank);
      if (sheet && min[1] < edge && max[1] < edge + 0.35 * (sheer + 1) && !(piece.covered && min[1] > deck - 0.2 && size[0] < 0.4 * L && Math.abs(at[2]) < 0.75 * whole.flank)) return { chapter: HULL, with: null, order: Math.floor(at[1] / (0.34 * (sheer + 0.6))) * 1000 + aft };
      if (matter === 'cloth' && big > 1.2) return { chapter: FITTING, with: null, order: 500 + at[1] };
      if (size[0] > 0.5 * L || (size[1] < 0.25 && size[0] * size[2] > 0.05 * L * whole.flank && max[1] < sheer + 0.6)) return { chapter: DECK, with: null, order: at[1] - size[0] };
      if (at[1] > mast || (size[1] > 0.3 * high(whole) && size[2] < 0.6 * whole.flank)) return { chapter: FITTING, with: null, order: 200 + at[1] };
      if (max[1] < sheer && !SEATS.has(matter) && size[1] < 0.5) return { chapter: DECK, with: null, order: 50 + aft };
      return big > 0.02 * L || matter === 'glass' ? { chapter: HOUSE, with: null, order: Math.floor(min[1] / 2.4) * 100 + (matter === 'glass' ? 50 : 0) + (SKIN.has(matter) ? 0 : 20) - Math.min(9, big) } : { chapter: FITTING, with: null, order: aft / L };
    },
    way: ({ chapter }, piece, whole) => {
      if (chapter === HULL) return outward(piece, whole);
      return { from: [0, reach(whole) * (chapter === FITTING ? 1.3 : 1), 0], spin: 0, runs: null, until: null };
    },
    // The two sides of the hull go away from the frames: the engine is seen between them.
    apart: (chapter, at, whole) => {
      const [x, y, z] = opened(chapter, at, whole);
      return [x, y, z + (chapter === HULL ? 0.55 * whole.flank * Math.sign(at[2]) : 0)];
    },
    round: slowly(58),
  };
};

// -- aircraft -------------------------------------------------------------------------------------------------------------
/** Turned with the engine: the propellers of the model, by where they are (nose, height, side, radius). */
const plane = (o: { props?: readonly (readonly [number, number, number, number])[]; pods?: readonly (readonly [Three, Three])[]; cabin: readonly [Three, Three]; gear: number; near?: boolean }): Trade => {
  const [ENGINE, STRUCTURE, WINGS, GEAR, CABIN_, SHEETS, PANES, LIGHTS] = [0, 1, 2, 3, 4, 5, 6, 7];
  return {
    chapters: [stage('engine', 0.17, 'light'), stage('structure', 0.17, 'light'), stage('wings', 0.16, 'light'), stage('gear', 0.09, 'light'), stage('cabin', 0.1, 'light'), stage('skin', 0.2, 'light'), stage('windows', 0.06, 'detail'), stage('lights', 0.05, 'bar')],
    near: [ENGINE],
    bare: GEAR,
    air: 0.95,
    leaves: { frame: STRUCTURE, wheels: GEAR },
    starts: { alone: LIGHTS, with: STRUCTURE, driven: LIGHTS },
    skin: SHEETS,
    slow: [CABIN_],
    place: (piece, whole) => {
      const { matter, min } = piece;
      const at = middleOf(piece);
      const size = sizeOf(piece);
      const aft = whole.max[0] - at[0];
      for (const [x, y, z, r] of o.props ?? []) {
        for (const side of z === 0 ? [1] : [1, -1])
          if (inside(piece, [x - 0.05, y - r * 1.05, side * z - r * 1.05], [x + 0.5 * r, y + r * 1.05, side * z + r * 1.05])) return { chapter: ENGINE, with: `propeller ${z === 0 ? '' : side}`, order: 1e4, runs: 'x' };
      }
      for (const [lo, hi] of o.pods ?? []) if (inside({ min: [min[0], min[1], Math.min(Math.abs(piece.min[2]), Math.abs(piece.max[2]))], max: [piece.max[0], piece.max[1], Math.max(Math.abs(piece.min[2]), Math.abs(piece.max[2]))] }, lo, hi) && !SKIN.has(matter)) return { chapter: ENGINE, with: null, order: 9e3 };
      if (LAMPS.has(matter)) return { chapter: LIGHTS, with: null, order: aft };
      const seated = inside(piece, o.cabin[0], o.cabin[1]);
      if (matter === 'glass') return seated && size[0] < 0.3 && size[1] < 0.3 ? { chapter: CABIN_, with: null, order: 50 } : { chapter: PANES, with: null, order: aft };
      if (seated) return { chapter: CABIN_, with: null, order: -Math.hypot(...size) };
      if (piece.max[1] < o.gear) return { chapter: GEAR, with: null, order: 900 + aft };
      if ((matter === 'steel' || matter === 'cast') && size[1] > 0.3 && min[1] < o.gear) return { chapter: GEAR, with: null, order: 800 + aft };
      if (matter === 'rubber' && size[0] < 1.6 && at[1] > o.gear) return { chapter: PANES, with: null, order: aft };
      // The skin, from the nose to the tail; the wings after the body, what is written on it last.
      const small = Math.hypot(...size) < 0.02 * long(whole);
      return { chapter: SHEETS, with: null, order: (small ? 2000 : 0) + (Math.abs(at[2]) > 1.15 * Math.abs(o.cabin[1][2]) ? 1000 + Math.abs(at[2]) * 10 : aft * 10) };
    },
    way: ({ chapter }, piece, whole) => {
      if (chapter === ENGINE) return { from: [reach(whole) * 0.6, 0, 0], spin: 0, runs: null, until: null };
      if (chapter === CABIN_) return { from: [0, reach(whole) * 0.8, 0], spin: 0, runs: null, until: null };
      if (chapter === GEAR) return { from: [0, -0.02, Math.sign(middleOf(piece)[2]) * reach(whole) * 0.8], spin: 0, runs: null, until: null };
      return outward(piece, whole);
    },
    apart: storeys([0, 0.12, 0.2, -0.1, 0.3, 1, 1.12, 1.15], [0.3, 0.8, 0.45]),
    round: slowly(52),
  };
};

const HELICOPTER: Trade = (() => {
  const [ENGINE, GEARS, STRUCTURE, SEATED, SHEETS, ROTOR, PANES, LIGHTS] = [0, 1, 2, 3, 4, 5, 6, 7];
  return {
    chapters: [stage('engine', 0.14, 'light'), stage('gearbox', 0.13, 'light'), stage('structure', 0.17, 'light'), stage('cabin', 0.12, 'light'), stage('skin', 0.2, 'light'), stage('rotor', 0.07, 'heavy'), stage('windows', 0.1, 'detail'), stage('lights', 0.07, 'bar')],
    near: [ENGINE, GEARS],
    bare: STRUCTURE,
    air: 0.95,
    tall: ROTOR,
    leaves: { frame: STRUCTURE, wheels: STRUCTURE },
    starts: { alone: LIGHTS, with: ROTOR, driven: LIGHTS },
    skin: SHEETS,
    slow: [SEATED],
    place: (piece, whole) => {
      const { matter, min, max } = piece;
      const at = middleOf(piece);
      const size = sizeOf(piece);
      const aft = whole.max[0] - at[0];
      if (LAMPS.has(matter)) return { chapter: LIGHTS, with: null, order: aft };
      if (min[1] > 2.6 && Math.abs(at[0] - 0.15) < 0.4 && matter === 'steel') return { chapter: GEARS, with: null, order: 5e3 };
      if (max[1] < 0.95) return { chapter: STRUCTURE, with: null, order: 9e3 + aft };
      if (inside(piece, [-0.6, 0.9, -0.86], [3.2, 2.3, 0.86]) && (matter !== 'glass' || size[0] < 0.25) && !(matter === 'rubber' && size[0] > 0.4 && size[1] > 0.4)) return { chapter: SEATED, with: null, order: -Math.hypot(...size) };
      if (matter === 'glass' || (matter === 'rubber' && at[1] > 1)) return { chapter: PANES, with: null, order: aft };
      if (at[0] < -5.9 && Math.abs(at[2]) > 0.1 && Math.abs(at[2]) < 0.5) return { chapter: ROTOR, with: 'tail rotor', order: 1e4, runs: 'z' };
      return { chapter: SHEETS, with: null, order: (Math.hypot(...size) < 0.3 ? 2000 : 0) + aft * 10 };
    },
    way: ({ chapter }, piece, whole) => {
      if (chapter === STRUCTURE) return { from: [0, -0.02, (Math.sign(middleOf(piece)[2]) || 1) * reach(whole)], spin: 0, runs: null, until: null };
      if (chapter === SHEETS || chapter === PANES) return outward(piece, whole);
      return { from: [0, reach(whole) * 0.8, 0], spin: 0, runs: null, until: null };
    },
    apart: storeys([0.35, 0.45, 0, 0.12, 0.8, 0.95, 1, 1], [0.35, 0.6, 1.3]),
    round: slowly(60),
  };
})();

// -- on rails, on a rope, in the air --------------------------------------------------------------------------------------
const METRO: Trade = (() => {
  const [AXLED, MOTORS, BOGIES, CHASSIS, BOXES, SEATED, SHEETS, PANES, LIGHTS] = [0, 1, 2, 3, 4, 5, 6, 7, 8];
  const wheels = [-4.93, -2.97, 2.72, 4.68];
  return {
    chapters: [stage('wheels', 0.1, 'light'), stage('engine', 0.11, 'light'), stage('bogies', 0.13, 'light'), stage('chassis', 0.13, 'light'), stage('equipment', 0.1, 'light'), stage('cabin', 0.13, 'light'), stage('body', 0.18, 'light'), stage('windows', 0.06, 'detail'), stage('lights', 0.06, 'bar')],
    near: [AXLED, MOTORS],
    bare: BOXES,
    air: 0.95,
    leaves: { frame: CHASSIS, wheels: BOXES },
    starts: { alone: MOTORS, with: BOGIES, driven: MOTORS },
    skin: SHEETS,
    slow: [SEATED, SHEETS],
    place: (piece, whole) => {
      const { matter, min, max } = piece;
      const at = middleOf(piece);
      const size = sizeOf(piece);
      const aft = whole.max[0] - at[0];
      if (LAMPS.has(matter) && at[1] > 1.1 && Math.abs(at[2]) > 1.2) return { chapter: LIGHTS, with: null, order: aft };
      if (LAMPS.has(matter)) return at[0] > 5 ? { chapter: LIGHTS, with: null, order: 900 } : { chapter: SEATED, with: null, order: 500 };
      const axle = wheels.findIndex((x) => min[0] > x - 0.42 && max[0] < x + 0.42);
      if (axle >= 0 && Math.abs((min[1] + max[1]) / 2 - 0.36) < 0.02 && size[0] > 0.12 && Math.abs(size[0] - size[1]) < 0.03 && Math.abs(at[2]) < 0.95) return { chapter: AXLED, with: size[2] > 1.5 ? null : `wheel ${axle} ${at[2] > 0}`, order: axle * 3 + (size[2] > 1.5 ? 0 : at[2] > 0 ? 1 : 2) - 50, runs: 'z' };
      if (max[1] < 1.0 && size[2] > 0.6 && Math.abs(at[2]) < 0.05 && size[0] < 0.6 && min[1] < 0.3) return { chapter: MOTORS, with: `motor ${Math.round(at[0] * 2)}`, order: -20 };
      const bogie = Math.abs(at[0] + 3.95) < 1.75 || Math.abs(at[0] - 3.7) < 1.75;
      if (bogie && max[1] < 1.03 && size[0] < 3.2) return { chapter: BOGIES, with: size[0] < 0.14 ? `bolts ${Math.round(at[0] * 2)} ${at[2] > 0}` : null, order: -Math.hypot(...size) - 10 };
      if (max[1] < 1.17 && size[0] > 5) return { chapter: size[1] > 0.1 ? CHASSIS : BOXES, with: null, order: 5e3 };
      if (max[1] < 1.06) return { chapter: BOXES, with: size[0] < 0.2 ? `louvres ${Math.round(at[0])} ${at[2] > 0}` : null, order: aft + 10 };
      const seated = max[1] < 3.16 && Math.abs(at[2]) < 1.36 && Math.max(Math.abs(min[2]), Math.abs(max[2])) < 1.385 && min[0] > -5.75 && max[0] < 5.35;
      if (matter === 'glass' || (matter === 'rubber' && at[1] > 1.5 && size[1] > 0.5 && size[0] < 3)) return { chapter: PANES, with: null, order: aft };
      if (seated) return { chapter: SEATED, with: Math.hypot(...size) < 0.3 ? `small ${Math.round(at[0])} ${at[2] > 0}` : null, order: (size[0] > 6 ? -100 : 0) + (at[1] < 1.5 ? -50 : 0) + aft };
      return { chapter: SHEETS, with: Math.hypot(...size) < 0.12 ? `rivets ${Math.round(at[0])} ${at[2] > 0}` : null, order: -Math.hypot(...size) };
    },
    way: ({ chapter }, piece, whole) => {
      const at = middleOf(piece);
      const far = reach(whole);
      const still = { spin: 0, runs: null, until: null } as const;
      if (chapter === CHASSIS || chapter === SEATED) return { ...still, from: [0, far * 1.2, 0] };
      if (chapter >= SHEETS) return Math.abs(at[2]) > 0.8 ? { ...still, from: [0, 0.1, Math.sign(at[2]) * far * 1.2] } : Math.abs(at[0]) > 5 ? { ...still, from: [Math.sign(at[0]) * far, 0.1, 0] } : { ...still, from: [0, far * 1.2, 0] };
      return { ...still, from: [0, 0.05, (Math.sign(at[2]) || 1) * far * 0.8] };
    },
    apart: storeys([-0.1, 0, 0.02, 0.35, 0.22, 0.6, 1, 1.05, 1.05], [0.06, 0.3, 1.1]),
    round: slowly(60),
  };
})();

const CABLE_CAR: Trade = (() => {
  const [GRIP, HANGER, STRUCTURE, DOORS, SEATED, SHEETS, PANES, LIGHTS] = [0, 1, 2, 3, 4, 5, 6, 7];
  return {
    chapters: [stage('grip', 0.22, 'light'), stage('hanger', 0.12, 'light'), stage('structure', 0.14, 'light'), stage('doors', 0.09, 'light'), stage('cabin', 0.12, 'light'), stage('body', 0.15, 'light'), stage('windows', 0.1, 'detail'), stage('lights', 0.06, 'bar')],
    near: [GRIP, HANGER],
    bare: SEATED,
    air: 0.95,
    leaves: { frame: SHEETS, wheels: SHEETS },
    starts: { alone: LIGHTS, with: LIGHTS, driven: LIGHTS },
    skin: SHEETS,
    slow: [],
    place: (piece) => {
      const { matter, min, max } = piece;
      const at = middleOf(piece);
      const size = sizeOf(piece);
      if (LAMPS.has(matter)) return { chapter: LIGHTS, with: null, order: 0 };
      if (min[1] > 2.74) return { chapter: GRIP, with: null, order: 500 - 100 * size[0] + at[0] };
      if (min[1] > 2.15) return { chapter: HANGER, with: null, order: 500 + at[1] };
      if (max[1] < 0.2 || (size[1] > 1.5 && size[0] < 0.4 && size[2] < 0.4 && matter === 'steel')) return { chapter: STRUCTURE, with: null, order: 500 + at[1] };
      if (Math.abs(at[0]) < 1.13 * 0.98 && Math.abs(at[2]) < 0.72 && Math.max(Math.abs(min[2]), Math.abs(max[2])) < 0.8) return { chapter: SEATED, with: null, order: at[1] };
      if (matter === 'glass' || (matter === 'rubber' && size[1] > 0.6)) return { chapter: PANES, with: null, order: Math.atan2(at[2], at[0]) };
      if (min[1] > 1.9 && (matter === 'rubber' || size[1] < 0.06)) return { chapter: DOORS, with: null, order: 500 };
      return { chapter: SHEETS, with: null, order: at[1] - Math.hypot(...size) };
    },
    way: ({ chapter }, piece, whole) => {
      const [x, , z] = middleOf(piece);
      const far = reach(whole);
      const still = { spin: 0, runs: null, until: null } as const;
      if (chapter === GRIP) return { ...still, from: [0, 0.05, (Math.sign(z) || 1) * 0.5] };
      if (chapter === HANGER || Math.hypot(x, z) < 0.3) return { ...still, from: [0, far, 0] };
      if (chapter === STRUCTURE) return { ...still, from: [x * 0.9, 0.05, z * 0.9] };
      return { ...still, from: [(far * 1.3 * x) / Math.hypot(x, z), 0.1, (far * 1.3 * z) / Math.hypot(x, z)] };
    },
    apart: storeys([1, 0.7, 0.05, 0.5, 0.1, 0.12, 0.14, 0.5], [1.6, 0.5, 1.6]),
    round: slowly(50),
  };
})();

const AIRSHIP: Trade = (() => {
  const [ENGINE, SEATED, SHEETS, PANES, LIGHTS] = [2, 3, 4, 5, 6];
  return {
    chapters: [stage('structure', 0.26, 'light'), stage('cells', 0.13, 'heavy'), stage('engine', 0.13, 'light'), stage('cabin', 0.15, 'light'), stage('envelope', 0.21, 'light'), stage('windows', 0.06, 'detail'), stage('lights', 0.06, 'bar')],
    near: [ENGINE],
    bare: 1,
    air: 0.95,
    leaves: { frame: 1, wheels: 1 },
    starts: { alone: LIGHTS, with: ENGINE, driven: LIGHTS },
    skin: SHEETS,
    slow: [],
    place: (piece, whole) => {
      const { matter, min, max } = piece;
      const at = middleOf(piece);
      const size = sizeOf(piece);
      const aft = whole.max[0] - at[0];
      for (const side of [1, -1]) if (inside(piece, [-0.5, 1.6, side * 3.2 - 1.15], [0.2, 3.9, side * 3.2 + 1.15])) return { chapter: ENGINE, with: `propeller ${side}`, order: 1e4, runs: 'x' };
      if (LAMPS.has(matter)) return { chapter: LIGHTS, with: null, order: aft };
      if (max[1] < 4.2 && Math.abs(at[2]) > 1.2) return { chapter: ENGINE, with: null, order: 2e4 };
      if (max[1] < 4.2 && matter === 'glass' && Math.hypot(...size) > 0.4) return { chapter: PANES, with: null, order: aft };
      if (max[1] < 4.2 && min[0] > -8) return { chapter: SEATED, with: Math.hypot(...size) < 0.25 ? `small ${Math.round(at[0])}` : null, order: SKIN.has(matter) && size[0] > 2 ? 900 : -Math.hypot(...size) };
      return { chapter: SHEETS, with: null, order: (size[0] > 20 ? 900 : 0) + aft };
    },
    way: ({ chapter }, piece, whole) => (chapter === SHEETS ? outward(piece, whole) : { from: [0, chapter === SEATED ? -0.3 : 0, chapter === SEATED ? 6 : 4 * Math.sign(middleOf(piece)[2] || 1)], spin: 0, runs: null, until: null }),
    apart: storeys([0.1, 0, -0.1, -0.25, 1, -0.3, 0.4], [0.2, 0.9, 1.1]),
    round: slowly(55),
  };
})();

const BALLOON: Trade = (() => {
  const [BURNER, BASKET, BOTTLES, RIGGING, SHEETS] = [0, 1, 2, 3, 4];
  return {
    chapters: [stage('burner', 0.17, 'light'), stage('basket', 0.17, 'light'), stage('bottles', 0.13, 'light'), stage('rigging', 0.13, 'light'), stage('envelope', 0.34, 'light'), stage('flame', 0.06, 'bar')],
    near: [BURNER, BASKET, BOTTLES, RIGGING],
    bare: SHEETS,
    air: 0.95,
    leaves: { frame: BOTTLES, wheels: BASKET },
    starts: { alone: BURNER, with: BURNER, driven: BURNER },
    skin: SHEETS,
    slow: [],
    place: (piece) => {
      const { matter, min, max } = piece;
      const at = middleOf(piece);
      if (LAMPS.has(matter)) return { chapter: 5, with: null, order: at[2] };
      if (min[1] > 4.5) return { chapter: SHEETS, with: null, order: Math.floor(at[1] / 2.2) * 100 + (Math.atan2(at[2], at[0]) / Math.PI + 1) * 12 };
      if (min[1] > 2.4 && max[1] < 3.2) return { chapter: BURNER, with: null, order: 500 };
      if (max[1] < 1.13 && matter === 'steel') return { chapter: BOTTLES, with: null, order: -10 };
      if (max[1] < 1.3) return { chapter: BASKET, with: null, order: at[1] };
      return { chapter: RIGGING, with: null, order: at[1] };
    },
    way: ({ chapter }, piece) => {
      const at = middleOf(piece);
      const still = { spin: 0, runs: null, until: null } as const;
      if (chapter === SHEETS) return { ...still, from: [at[0] * 0.8, 3, at[2] * 0.8] };
      return { ...still, from: [0, 1.4, 0] };
    },
    apart: (chapter, at) => (chapter === SHEETS ? [at[0] * 0.55, 1.5 + (at[1] - 14) * 0.12, at[2] * 0.55] : chapter === BURNER || chapter === 5 ? [0, 1, 0] : chapter === RIGGING ? [at[0] * 0.4, 0.6, at[2] * 0.4] : [0, 0, chapter === BOTTLES ? Math.sign(at[2]) * 0.8 : 0]),
    round: slowly(50),
  };
})();

const MACHINES: Readonly<Record<string, Machine>> = {
  metro_head: { gear: 'mech_metro', trade: METRO, sheet: 1.9 },
  cable_cabin: { gear: 'mech_cable', trade: CABLE_CAR },
  boat_sail: { gear: 'mech_sail', trade: ship({ deck: 1, sheer: 1.15, mast: 2.4 }), sheet: 1.5 },
  boat_fishing: { gear: 'mech_fishing', trade: ship({ deck: 0.62, sheer: 1.0, mast: 2.7 }), sheet: 1.1 },
  boat_speed: { gear: 'mech_speed', trade: ship({ deck: 0.8, sheer: 0.9, mast: 1.62, outboard: -3.62 }), sheet: 1.0 },
  boat_tug: { gear: 'mech_tug', trade: ship({ deck: 0.9, sheer: 1.9, mast: 7.45 }), sheet: 2.6 },
  boat_ferry: { gear: 'mech_ferry', trade: ship({ deck: 2.05, sheer: 2.2, mast: 9.2 }), sheet: 3 },
  boat_cargo: { gear: 'mech_cargo', trade: ship({ deck: 5.5, sheer: 5.7, mast: 19.7, cargo: [-38.2, 49] }), sheet: 9 },
  plane_airliner: { gear: 'mech_airliner', trade: plane({ pods: [[[0, 0.1, 3.7], [6, 2.5, 6.4]]], cabin: [[0, 0, 0], [0, 0, 1.9]], gear: 0.2 }), sheet: 2.9 },
  plane_light: { gear: 'mech_light', trade: plane({ props: [[3.045, 1.24, 0, 0.98]], pods: [[[2.0, 0.6, 0], [3.1, 1.7, 0.5]]], cabin: [[-1.0, 0.9, -0.56], [1.5, 2.06, 0.56]], gear: 0.9 }), sheet: 0.75 },
  plane_sea: { gear: 'mech_sea', trade: plane({ props: [[3.225, 3.77, 2.75, 1.28]], pods: [[[1.8, 3.3, 2.1], [3.3, 4.2, 3.5]]], cabin: [[-3.0, 1.9, -0.86], [6.2, 3.7, 0.86]], gear: 1.13 }), sheet: 1.5 },
  heli_city: { gear: 'mech_heli', trade: HELICOPTER, sheet: 0.75 },
  airship: { gear: 'mech_airship', trade: AIRSHIP, sheet: 4.4 },
  balloon_hot: { gear: 'mech_balloon', trade: BALLOON, sheet: 2.4 },
};

/** Vehicles whose inside is known, by the name of their model; the others are cut in plates (`xr/making/cut.ts`). */
export const INSIDES: Readonly<Record<string, Machine>> = {
  ...Object.fromEntries(Object.entries(ROAD_VEHICLES).map(([id, vehicle]) => [id, { gear: vehicle.gear, trade: road(vehicle) }])),
  ...MACHINES,
};
