/**
 * Tour line of a world without a town (V01): one closed ring round the world with pods that run on it, so the ride view
 * has something to board where there is no metro. The ring follows the shape of the world (circular); the domain and the
 * template decide the rest: each pod of the line is another craft, a submarine, a bathysphere or a diver of glass under
 * the sea, an airship, a flying saucer or a flying ship in the air and in space, and the template says which one leads; the rail is a round tube, a flat light band or a string of beads, tinted by the
 * template palette, and its radius and height differ a little from template to template. Everything is relative to the
 * world size and a pure function of the template and the time. The default plate keeps the reference image untouched: no
 * tour there, and none in a town (it has its metro).
 */
import { templateHasCity, worldSize } from './city';
import { hashSeed } from './prng';
import { templateKeepsPlate } from './town';
import type { WorldTemplate } from './types';
import { stopWhenStill, type RidePose, type RideRoute } from './ride';
import { cabinPoint, RIDE_EYES, type CabinKind, type CabinPlace, type SeatVec } from './ride-seats';

export type TourDomain = 'sea' | 'sky';
export type TourVehicle = 'tour_sub' | 'tour_bathy' | 'tour_diver' | 'tour_zeppelin' | 'tour_saucer' | 'tour_galleon';
export type RailStyle = 'tube' | 'band' | 'beads';

/**
 * The craft (`scripts/blender/build_tour.py`), in their own metres: the cabin one sits in (`ride-seats.ts`), length nose to tail, the middle of that
 * length from the origin of the model (`cx`), and `share`, the length on the ring in shares of the world. A person is about the same size in all
 * six: the airship is long and the bathysphere a ball, which is drawn a little larger than life so that it is seen from the shore.
 */
export const TOUR_VEHICLES: Readonly<Record<TourVehicle, { domain: TourDomain; cabin: CabinKind; length: number; cx: number; share: number }>> = {
  tour_sub: { domain: 'sea', cabin: 'sub', length: 14.5, cx: -0.61, share: 0.035 },
  tour_bathy: { domain: 'sea', cabin: 'bathy', length: 4.28, cx: 0, share: 0.02 },
  tour_diver: { domain: 'sea', cabin: 'diver', length: 7.74, cx: -0.33, share: 0.026 },
  tour_zeppelin: { domain: 'sky', cabin: 'zeppelin', length: 36.79, cx: -3.4, share: 0.065 },
  tour_saucer: { domain: 'sky', cabin: 'saucer', length: 8.96, cx: 0, share: 0.028 },
  tour_galleon: { domain: 'sky', cabin: 'galleon', length: 20.92, cx: -0.34, share: 0.054 },
};

/** What turns on a craft: its file, where its hub is (metres of the craft: forward, up, to the right), its radius and box middle along the axis, turns a second. */
export interface TourSpinner {
  readonly file: string;
  readonly at: SeatVec;
  readonly r: number;
  readonly mid: number;
  readonly turns: number;
}
const ENGINE = { file: 'tour_propeller', r: 1.35, mid: 0.115, turns: 2.6 } as const;
export const TOUR_SPINNERS: Readonly<Record<TourVehicle, readonly TourSpinner[]>> = {
  tour_sub: [{ file: 'tour_screw', at: [-7.6, 2, 0], r: 0.55, mid: -0.055, turns: 1.4 }],
  tour_bathy: [],
  tour_diver: [],
  tour_zeppelin: [{ ...ENGINE, at: [-0.2, 6.6, -5.95] }, { ...ENGINE, at: [-0.2, 6.6, 5.95], turns: -2.6 }],
  tour_saucer: [],
  tour_galleon: [{ ...ENGINE, at: [-7.25, 2.02, 0], turns: 1.6 }],
};

const VEHICLES: Readonly<Record<TourDomain, readonly TourVehicle[]>> = { sea: ['tour_sub', 'tour_bathy', 'tour_diver'], sky: ['tour_zeppelin', 'tour_saucer', 'tour_galleon'] };
const RAILS: readonly RailStyle[] = ['tube', 'band', 'beads'];

export interface Tour {
  readonly domain: TourDomain;
  /** The craft of the line from its lead: each pod is another one. */
  readonly vehicles: readonly TourVehicle[];
  readonly rail: RailStyle;
  /** Size of the world, ring radius, height above the ground of the foot of a pod (the rail passes just under it) and size of the rail, in plate units. */
  readonly size: number;
  readonly radius: number;
  readonly height: number;
  readonly girth: number;
  /** Speed along the ring (plate units per second) and length of the ring. */
  readonly speed: number;
  readonly length: number;
  /** Pods on the ring, and the way from the middle of one to the middle of the next (plate units). */
  readonly pods: number;
  readonly gap: number;
  /** Template palette colour that tints the rail. */
  readonly tint: string;
}

/** Ring height above the ground (share of the world size): a sky ring flies above the tallest crystals and spires (seen: at 0.16 an airship ran through the crystals of Aurora Night). */
const HEIGHT_SHARE: Readonly<Record<TourDomain, number>> = { sea: 0.07, sky: 0.27 };
const GIRTH_SHARE = 0.02;
const SPEED_SHARE = 0.045;
/** The ring takes a lap of this many seconds at least, whatever the world size. */
const MIN_LAP_SEC = 70;
const PODS = 3;
/** From the middle of a pod to the next: this many lengths of the longest, and metres enough for the camera of the film to pass between two of them. */
const POD_GAP = 2.4;
const POD_ROOM = 20;

/** The tour of a template, or null where there is none (a town, the default plate). */
export function tourOf(template: WorldTemplate): Tour | null {
  if (templateHasCity(template) || templateKeepsPlate(template)) return null;
  const size = worldSize(template);
  const domain: TourDomain = template.fx.environment === 'underwater' ? 'sea' : 'sky';
  const h = hashSeed(0x7041, template.id);
  const choice = VEHICLES[domain];
  const vehicles = Array.from({ length: PODS }, (_, pod) => choice[((h >>> 2) + pod) % choice.length]!);
  const rail = RAILS[(h >>> 1) % RAILS.length]!;
  const radius = size * (0.26 + 0.08 * (((h >>> 8) % 100) / 99)); // each template its own ring
  const height = size * HEIGHT_SHARE[domain] * (0.85 + 0.3 * (((h >>> 16) % 100) / 99));
  const length = 2 * Math.PI * radius;
  return {
    domain,
    vehicles,
    rail,
    size,
    radius,
    height,
    girth: size * GIRTH_SHARE,
    speed: Math.min(size * SPEED_SHARE, length / MIN_LAP_SEC),
    length,
    pods: PODS,
    gap: Math.max(...vehicles.map((v) => size * TOUR_VEHICLES[v].share * Math.max(POD_GAP, POD_ROOM / TOUR_VEHICLES[v].length))),
    tint: template.palette.primary,
  };
}

/** The craft of a pod: its model, the cabin one sits in, its length on the ring (`span`) and the plate units in one of its metres. */
export function podCraft(tour: Tour, pod: number): { readonly file: TourVehicle; readonly cabin: CabinKind; readonly cx: number; readonly span: number; readonly metre: number } {
  const file = tour.vehicles[pod % tour.vehicles.length]!;
  const { cabin, cx, length, share } = TOUR_VEHICLES[file];
  const span = tour.size * share;
  return { file, cabin, cx, span, metre: span / length };
}

/** Position and heading (radians, atan2(dz, dx)) at arc `s`, running counter-clockwise from above. */
export function tourFrame(tour: Tour, s: number): { x: number; z: number; angle: number } {
  const a = s / tour.radius;
  return { x: tour.radius * Math.cos(a), z: tour.radius * Math.sin(a), angle: a + Math.PI / 2 };
}

/** Stops of the line per lap, and how long the pods wait at each (seconds). The song starts at a stop, so the ride never begins with a jolt. */
export const TOUR_STOPS = 3;
export const TOUR_DWELL_SEC = 6;
/** A leg between two stops is run with a smoothstep, whose peak speed is 1.5 times its mean: the leg lasts 1.5x longer so the peak equals `tour.speed`. */
const LEG_STRETCH = 1.5;

const legOf = (tour: Tour): { spacing: number; travel: number; total: number } => {
  const spacing = tour.length / TOUR_STOPS;
  const travel = (LEG_STRETCH * spacing) / tour.speed;
  return { spacing, travel, total: travel + TOUR_DWELL_SEC };
};

/** True while the pods wait at a stop at time `t`. Pure. */
export const tourDwelling = (tour: Tour, t: number): boolean => {
  const { total } = legOf(tour);
  return Math.max(0, t) % total < TOUR_DWELL_SEC;
};

/**
 * Distance run by the lead of the line at time `t`: it waits `TOUR_DWELL_SEC` at every stop (a third of a lap), then eases
 * out, runs and eases into the next one. Every pod shares this run, shifted by its place in the line, so the line stops
 * and leaves as one. Pure and continuous, never faster than `tour.speed`.
 */
export const tourRun = (tour: Tour, t: number): number => {
  const { spacing, travel, total } = legOf(tour);
  const u = Math.max(0, t);
  const leg = Math.floor(u / total);
  const r = u - leg * total - TOUR_DWELL_SEC;
  if (r <= 0) return leg * spacing;
  const f = Math.min(1, r / travel);
  return leg * spacing + spacing * f * f * (3 - 2 * f);
};

/** Arc of the middle of pod `pod` at time `t` (pod 0 leads). */
export const podArc = (tour: Tour, pod: number, t: number): number => tourRun(tour, t) - pod * tour.gap;

/** Middle of pod `pod` at time `t`, on the ring, with its heading. */
export function podBody(tour: Tour, pod: number, t: number): CabinPlace {
  const f = tourFrame(tour, podArc(tour, pod, t));
  return { x: f.x, y: tour.height, z: f.z, hx: Math.cos(f.angle), hz: Math.sin(f.angle) };
}

/** The same pod by the origin of its cabin, which is not the middle of its length. */
export function podPlace(tour: Tour, pod: number, t: number): CabinPlace {
  const body = podBody(tour, pod, t);
  const { cx, metre } = podCraft(tour, pod);
  return { ...body, ...cabinPoint(body, [-cx, 0, 0], metre) };
}

/** The route of the ride view: the passenger sits in the seat of pod `pod`. */
export function tourRoute(tour: Tour, pod = 0): RideRoute {
  const { cabin: kind, span, metre } = podCraft(tour, pod);
  const place = (t: number): CabinPlace => podPlace(tour, pod, t);
  const at = (t: number): RidePose => {
    const p = place(t);
    return { ...p, ...cabinPoint(p, RIDE_EYES[kind], metre), moving: !tourDwelling(tour, t) };
  };
  return {
    id: `tour-${pod}`,
    kind: 'tour',
    size: span,
    at,
    cabin: { kind, metre, at: place, body: (t) => podBody(tour, pod, t) },
    sound: tour.domain === 'sea' ? 'water' : 'air',
    stopAt: stopWhenStill(at),
  };
}

/** Every pod of the tour as a route, in order. */
export const tourRoutes = (tour: Tour): RideRoute[] => Array.from({ length: tour.pods }, (_, pod) => tourRoute(tour, pod));
