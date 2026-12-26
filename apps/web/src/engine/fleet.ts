/**
 * What moves by itself round a town, whatever the notes do: the service vehicles of its streets (their driving is in `traffic.ts`),
 * the boats of its river and the aircraft of its sky. Every craft has its real size; every pose is a pure function of `(plan, t)`.
 *
 *  - **Boats** sail between two bridges, never under one: each reach of the river is a closed course, down on one side, back on the
 *    other, and all the boats of a reach keep the same speed, so none ever runs into the next.
 *  - **Aircraft** circle above the river ring, where no tower stands, each at its own height; the airliner crosses the sky high up.
 */
import { BEACH_WIDTH, riverRadius, type City } from './city';
import { hashSeed, mulberry32, uniform } from './prng';
import { templateIsCity } from './town';
import type { Pose } from './motion';
import type { WorldTemplate } from './types';

/** Plate units in one real metre of a town (its 4.26 m car is 0.17 long), times the scale of the city's own urban norm (`City.propScale`). */
export const FLEET_METRE = 0.04;
/** Height of the water of the river, and how much of a hull is modelled below its water line (metres). */
const WATER_Y = 0.007;
const HULL_UNDER = 0.6;

/** A service vehicle: its model and its real length in metres. */
export interface ServiceVehicle {
  readonly file: string;
  readonly length: number;
}

/** The vehicles seen in turn in the streets of a city: taxis and vans often, a fire engine rarely. */
export const SERVICE_VEHICLES: readonly ServiceVehicle[] = [
  { file: 'cab_taxi', length: 4.66 },
  { file: 'bus_city', length: 12.02 },
  { file: 'van_delivery', length: 5.62 },
  { file: 'cab_taxi', length: 4.66 },
  { file: 'car_police', length: 4.72 },
  { file: 'bus_double', length: 10.93 },
  { file: 'lorry_box', length: 8.36 },
  { file: 'cab_taxi', length: 4.66 },
  { file: 'van_ambulance', length: 5.64 },
  { file: 'van_delivery', length: 5.62 },
  { file: 'cab_taxi', length: 4.66 },
  { file: 'fire_engine', length: 8.71 },
];

export const serviceAt = (slot: number): ServiceVehicle => SERVICE_VEHICLES[slot % SERVICE_VEHICLES.length]!;

export interface Craft {
  readonly file: string;
  /** Number of the craft in the fleet: its paint comes from it. */
  readonly id: number;
  /** Distance from the centre at which the growing town has reached it. */
  readonly reach: number;
  /** Where it is, relative to nothing but the time. */
  readonly at: (t: number) => Pose;
}

type Theme = 'city' | 'country' | 'old' | 'none';

/** Which craft suit a world: a modern city, a village of today, a walled town, or a place of tales where nothing with an engine goes. */
export function fleetThemeOf(template: Pick<WorldTemplate, 'id' | 'mappings'>): Theme {
  if (templateIsCity(template)) return 'city';
  if (/haunted|enchanted|kiroween|halloween|aurora|nocturne/.test(template.id)) return 'none';
  return /citadel|bastion|walled/.test(template.id) ? 'old' : 'country';
}

/** Length and beam of the boats in metres, and how fast they go (metres a second as the eye wants it on a small plate). */
const BOATS = {
  boat_speed: { length: 7.9, speed: 9 },
  boat_fishing: { length: 8.9, speed: 3.2 },
  boat_sail: { length: 11.6, speed: 3.6 },
  boat_tug: { length: 24.6, speed: 4 },
  boat_ferry: { length: 29.2, speed: 5 },
  boat_cargo: { length: 118, speed: 4 },
} as const;
type Boat = keyof typeof BOATS;

const FLEETS: Readonly<Record<Theme, readonly (readonly Boat[])[]>> = {
  city: [['boat_ferry', 'boat_tug'], ['boat_speed', 'boat_speed'], ['boat_sail', 'boat_fishing', 'boat_sail'], ['boat_cargo', 'boat_sail']],
  country: [['boat_sail', 'boat_fishing'], ['boat_ferry', 'boat_sail'], ['boat_speed'], ['boat_fishing', 'boat_sail', 'boat_fishing']],
  old: [['boat_fishing'], ['boat_sail', 'boat_fishing'], ['boat_fishing', 'boat_fishing'], ['boat_sail']],
  none: [],
};

const TAU = Math.PI * 2;
/** Side of a reach on which a boat goes with the angle, as a share of the half width. */
const SIDE = 0.45;

/** The reaches of the river: arcs of angle between two bridges, clear of both. */
export function reachesOf(city: City): readonly (readonly [number, number])[] {
  const river = city.river;
  if (!river) return [];
  const crossings = city.bridges
    .filter((b) => !b.closed)
    .map((b) => {
      const mid = (b.from + b.to) / 2;
      return ((b.axis === 'x' ? Math.atan2(b.at, mid) : Math.atan2(mid, b.at)) + TAU) % TAU;
    })
    .sort((a, b) => a - b);
  if (crossings.length === 0) return [[0, TAU * 0.96]];
  const clear = (city.streetHalf + 0.6 * river.halfWidth + 0.35) / river.radius;
  return crossings.map((a, i) => [a + clear, (i + 1 < crossings.length ? crossings[i + 1]! : crossings[0]! + TAU) - clear] as const).filter(([a, b]) => b - a > 0.3);
}

/** A closed course in one reach: with the angle on the outer side, round, and back on the inner side. */
function courseOf(city: City, [from, to]: readonly [number, number]): { length: number; at: (s: number) => { x: number; z: number } } {
  const river = city.river!;
  const lane = river.halfWidth * SIDE;
  const span = (to - from) * river.radius;
  const turn = Math.PI * lane;
  const length = 2 * (span + turn);
  const spot = (angle: number, out: number, past: number): { x: number; z: number } => {
    const a = angle + past / river.radius;
    const r = riverRadius(river, Math.cos(a), Math.sin(a)) + out;
    return { x: Math.cos(a) * r, z: Math.sin(a) * r };
  };
  return {
    length,
    at: (s) => {
      let u = ((s % length) + length) % length;
      if (u < span) return spot(from + u / river.radius, lane, 0);
      u -= span;
      if (u < turn) return spot(to, lane * Math.cos(u / lane), lane * Math.sin(u / lane));
      u -= turn;
      if (u < span) return spot(to - u / river.radius, -lane, 0);
      u -= span;
      return spot(from, -lane * Math.cos(u / lane), -lane * Math.sin(u / lane));
    },
  };
}

function boatsOf(city: City, theme: Theme, seed: number): Craft[] {
  const river = city.river;
  if (!river) return [];
  const metre = FLEET_METRE * city.propScale;
  const wide = river.halfWidth * 2;
  const out: Craft[] = [];
  reachesOf(city).forEach((reach, r) => {
    const names = (FLEETS[theme][r % Math.max(1, FLEETS[theme].length)] ?? []).filter((n) => BOATS[n].length * metre < wide * 0.55);
    if (names.length === 0) return;
    const course = courseOf(city, reach);
    const speed = Math.min(...names.map((n) => BOATS[n].speed)) * metre;
    const rng = mulberry32(hashSeed(seed, `reach:${r}`));
    const start = uniform(rng, 0, course.length);
    names.forEach((file, i) => {
      const half = (BOATS[file].length * metre) / 2;
      const phase = uniform(rng, 0, TAU);
      const small = Math.min(1, 9 / BOATS[file].length); // a small boat dances on the water, a ship hardly
      out.push({
        file,
        id: out.length,
        reach: river.radius,
        at: (t) => {
          const s = start + (i * course.length) / names.length + speed * t;
          const bow = course.at(s + half * 0.7);
          const stern = course.at(s - half * 0.7);
          return {
            x: (bow.x + stern.x) / 2,
            y: WATER_Y + (-HULL_UNDER + 0.05 * small * Math.sin(t * 1.3 + phase)) * metre,
            z: (bow.z + stern.z) / 2,
            yaw: Math.atan2(bow.z - stern.z, bow.x - stern.x),
            pitch: 0.018 * small * Math.sin(t * 1.1 + phase),
            roll: 0.035 * small * Math.sin(t * 0.8 + phase * 2) + (file === 'boat_sail' ? 0.09 : 0),
          };
        },
      });
    });
  });
  return out;
}

/** What does not move: the lighthouse on the outer bank, the buoys between the two ways, the pontoon along the inner bank. */
function mooringsOf(city: City, theme: Theme): Craft[] {
  const river = city.river;
  if (!river || theme === 'none') return [];
  const metre = FLEET_METRE * city.propScale;
  const out: Craft[] = [];
  const stand = (file: string, angle: number, off: number, y: number, bob = 0): void => {
    const r = riverRadius(river, Math.cos(angle), Math.sin(angle)) + off;
    const pose = { x: Math.cos(angle) * r, y, z: Math.sin(angle) * r, yaw: angle + Math.PI / 2 };
    out.push({ file, id: out.length, reach: river.radius, at: bob === 0 ? () => pose : (t) => ({ ...pose, pitch: bob * Math.sin(t * 1.2 + angle * 9), roll: bob * Math.sin(t * 0.9 + angle * 5) }) });
  };
  const reaches = reachesOf(city);
  reaches.forEach(([a, b], i) => {
    if (theme !== 'old') for (const f of [0.2, 0.8]) stand('sea_buoy', a + (b - a) * f, 0, WATER_Y - 0.6 * metre, 0.09);
    if (i % 2 === 0) stand('sea_pontoon', a + (b - a) * 0.42, -(river.halfWidth * 0.97 - 2 * metre), WATER_Y - HULL_UNDER * metre);
  });
  if (reaches.length > 0) stand('sea_lighthouse', (reaches[0]![0] + reaches[0]![1]) / 2, river.halfWidth + BEACH_WIDTH * 0.45, 0);
  return out;
}

/** An aircraft that flies round the town above its river: height and radius in metres above the ground and shares of the ring. */
function circling(city: City, file: string, id: number, { ring, up, speed, phase, way = 1, bank = 0, sway = 0 }: { ring: number; up: number; speed: number; phase: number; way?: 1 | -1; bank?: number; sway?: number }): Craft {
  const metre = FLEET_METRE * city.propScale;
  const radius = (city.river ? city.river.radius : city.half) * ring;
  return {
    file,
    id,
    reach: 0,
    at: (t) => {
      const a = phase + (way * speed * metre * t) / radius;
      return {
        x: Math.cos(a) * radius,
        y: (up + sway * Math.sin(t * 0.11 + phase * 3)) * metre,
        z: Math.sin(a) * radius,
        yaw: a + (way * Math.PI) / 2,
        pitch: 0,
        roll: way * bank,
      };
    },
  };
}

function aircraftOf(city: City, theme: Theme, seed: number): Craft[] {
  const rng = mulberry32(hashSeed(seed, 'aircraft'));
  const from = uniform(rng, 0, TAU);
  const out: Craft[] = [];
  const add = (file: string, o: Parameters<typeof circling>[3]): void => void out.push(circling(city, file, out.length, o));
  if (theme === 'city') {
    add('heli_city', { ring: 0.99, up: 118, speed: 24, phase: from, bank: 0.12 });
    add('airship', { ring: 0.9, up: 240, speed: 8, phase: from + 2.4, way: -1, sway: 6 });
    add('plane_light', { ring: 1.12, up: 180, speed: 34, phase: from + 4, bank: 0.2 });
  }
  if (theme === 'country') {
    add('plane_sea', { ring: 1.08, up: 150, speed: 34, phase: from + 1, bank: 0.18 });
    add('plane_light', { ring: 0.96, up: 210, speed: 30, phase: from + 3.6, way: -1, bank: 0.2 });
  }
  if (theme === 'country' || theme === 'old') {
    for (let i = 0; i < 4; i += 1) add('balloon_hot', { ring: 0.8 + 0.11 * i, up: 85 + 38 * ((i * 2) % 4), speed: 1.6, phase: from + 0.5 + i * 1.45, sway: 9 });
  }
  return out;
}

export interface Fleet {
  readonly boats: readonly Craft[];
  readonly moorings: readonly Craft[];
  readonly aircraft: readonly Craft[];
}

/** The boats, moorings and aircraft of a town. Pure in the city, the template and the seed. */
export function fleetOf(city: City, template: Pick<WorldTemplate, 'id' | 'mappings'>, seed: number): Fleet {
  const theme = fleetThemeOf(template);
  return { boats: boatsOf(city, theme, seed), moorings: mooringsOf(city, theme), aircraft: aircraftOf(city, theme, seed) };
}
