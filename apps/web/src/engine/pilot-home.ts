/**
 * The autopilot: takes a vehicle from where its driver left it back to its own route, and joins it there without a cut. What flies draws one curve to the
 * place its route will have when it arrives, over what stands between. What rolls or floats finds a way round the houses (streets first), drives it, and
 * slips into its own place as the route comes by. A train catches up with its timetable along its rails.
 * Pure but for its own state: the host gives the time of the song and the time gone by.
 */
import { drive, HANDS_OFF, PILOTS, type PilotSpec, type PilotState } from './pilot';
import type { PilotGroundWorld } from './pilot-world';
import type { CabinKind, CabinPlace } from './ride-seats';

type Place = CabinPlace & { readonly pitch?: number; readonly roll?: number };

export interface HomeWay {
  readonly kind: CabinKind;
  /** The cabin on its own route. */
  readonly at: (t: number) => Place;
  readonly world: PilotGroundWorld;
  /** The lean of a plane that flies level. */
  readonly level: number;
  /** Asphalt: wheels prefer it. */
  readonly street?: (x: number, z: number) => boolean;
}

/** One instant of the way back. `arrived`: the vehicle is on its route again. */
export interface HomeStep {
  readonly state: PilotState;
  readonly arrived: boolean;
}

/** The song has jumped when its time and the clock part by more than this (seconds). */
const JUMP = 0.6;
/** Longest step of a steered vehicle (seconds). */
const STEP = 0.05;

const clamp = (v: number, lo: number, hi: number): number => Math.max(lo, Math.min(hi, v));
const smooth = (f: number): number => { const s = clamp(f, 0, 1); return s * s * (3 - 2 * s); };
const mix = (a: number, b: number, f: number): number => a + (b - a) * f;
const around = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));
const yawOf = (p: Place): number => Math.atan2(p.hz, p.hx);

export class HomeTrip {
  private leg: Leg;
  private last: number;

  constructor(private readonly way: HomeWay, private state: PilotState, t: number, private playing: boolean) {
    this.last = t;
    this.leg = plan(way, state, t, playing);
  }

  step(dt: number, t: number, playing: boolean): HomeStep {
    const went = t - this.last;
    const jumped = went < -1e-3 || Math.abs(went - (playing ? dt : 0)) > JUMP;
    this.last = t;
    if (jumped || playing !== this.playing) { // the route is elsewhere now: another way from here
      this.playing = playing;
      this.leg = plan(this.way, this.state, t, playing);
    }
    // with the song when it plays (a slow picture must not make it late), else with the clock
    const next = this.leg(this.state, playing && !jumped ? Math.max(0, went) : dt, t);
    this.state = next.state;
    return next;
  }
}

type Leg = (s: PilotState, dt: number, t: number) => HomeStep;

function plan(way: HomeWay, s: PilotState, t: number, playing: boolean): Leg {
  const { class: kind } = PILOTS[way.kind];
  return kind === 'rail' ? catchUp(s, t) : kind === 'road' || kind === 'boat' ? driveHome(way, s, t, playing) : flyHome(way, s, t, playing);
}

// ---- rails -----------------------------------------------------------------------------------------------------------

/** The driver's lead or delay on the timetable melts away. */
function catchUp(s: PilotState, t0: number): Leg {
  const lead = s.way - t0;
  const long = clamp(Math.abs(lead) / 1.2, 2.5, 45);
  let gone = 0;
  return (now, dt, t) => {
    gone += dt;
    const way = Math.max(0, t + lead * (1 - smooth(gone / long)));
    return { state: { ...now, way, speed: dt > 0 ? (way - now.way) / dt : now.speed }, arrived: gone >= long };
  };
}

// ---- in the air and under the water ---------------------------------------------------------------------------------

const FLIGHT = { least: 3.5, most: 45, clear: 4, probes: 32 } as const;
/** Curves tried one after the other until one touches nothing: how much longer, and how soon it is at its full height. */
const TRIES = [[1, 0.25], [1.35, 0.25], [1, 0.12], [1.35, 0.12], [1.8, 0.2], [1.8, 0.08]] as const;
/**
 * What hovers beside a wall rises on the spot first, and what hovers under a bridge comes out from under it: seconds between two looks at the way and at
 * most, the speed (m/s) under which it does so, how far (m) it looks for open sky and how much of it it wants.
 */
const RISE = { look: 0.4, most: 14, slow: 14, far: 60, sky: 40 } as const;

/** One curve from here to the route, with the speed it has now and the speed the route will have. Of several, the first that touches nothing. */
function flyHome(way: HomeWay, s: PilotState, t0: number, playing: boolean, risen = 0): Leg {
  const { at, world } = way;
  const spec = PILOTS[way.kind];
  const { metre } = world;
  const pace = (spec.cruise ? spec.cruise * 1.3 : spec.top * 0.85) * metre;
  const meet = (sec: number): Place => at(playing ? t0 + sec : t0);
  // the first instant at which it can be where its route is, time to turn round included
  let long: number = FLIGHT.most;
  let least = Infinity;
  for (let sec = FLIGHT.least; sec <= FLIGHT.most; sec += 0.5) {
    const p = meet(sec);
    const [dx, dy, dz] = [p.x - s.x, p.y - s.y, p.z - s.z];
    const far = Math.hypot(dx, dz);
    const bearing = far > 5 * metre ? Math.atan2(dz, dx) : s.yaw;
    const turns = spec.class === 'plane' ? (Math.abs(around(bearing - s.yaw)) + Math.abs(around(yawOf(p) - bearing))) / spec.turn : Math.abs(around(yawOf(p) - s.yaw)) / spec.turn / 2;
    const need = Math.max(far / pace, Math.abs(dy) / (spec.climb * metre * 1.2)) * 1.25 + turns * 0.8;
    if (need <= sec) { long = sec; break; }
    if (need / sec < least) [least, long] = [need / sec, sec];
  }
  let found = curveHome(way, s, t0, playing, long, TRIES[0][1]);
  for (const [more, rush] of TRIES.slice(1)) {
    if (found.hits === 0) break;
    const other = curveHome(way, s, t0, playing, long * more, rush);
    if (other.hits < found.hits) found = other;
  }
  if (found.hits === 0 || spec.class !== 'hover' || Math.abs(s.speed) > RISE.slow || risen >= RISE.most) return follow(way, found);
  const out = wayOut(world, s);
  let up = 0;
  let next: Leg | null = null;
  return (now, dt, t) => {
    if (next) return next(now, dt, t);
    up += dt;
    const state = drive(way.kind, now, out === null ? { ...HANDS_OFF, lift: 1 } : { ...HANDS_OFF, gas: Math.abs(around(out - now.yaw)) < 0.5 ? 0.25 : 0, steer: clamp(around(out - now.yaw) * 2, -1, 1) }, dt, world, way.level);
    if (up >= RISE.look) next = flyHome(way, state, t, playing, risen + up);
    return { state, arrived: false };
  };
}

/** The heading to the nearest open sky; null: it is overhead already, or nowhere near. */
function wayOut(world: PilotGroundWorld, s: PilotState): number | null {
  const { metre } = world;
  const open = (x: number, z: number): boolean => {
    for (let up = 0; up <= RISE.sky; up += 3) if (!world.free(x, s.y + up * metre, z, s.yaw)) return false;
    return true;
  };
  if (open(s.x, s.z)) return null;
  const ways = Array.from({ length: 16 }, (_, i) => s.yaw + (i * Math.PI) / 8);
  for (let far = 4; far <= RISE.far && ways.length > 0; far += 4) {
    for (let i = ways.length - 1; i >= 0; i -= 1) {
      const [x, z] = [s.x + Math.cos(ways[i]!) * far * metre, s.z + Math.sin(ways[i]!) * far * metre];
      if (!world.free(x, s.y, z, ways[i]!)) ways.splice(i, 1);
      else if (open(x, z)) return ways[i]!;
    }
  }
  return null;
}

interface Curve {
  readonly long: number;
  readonly end: Place;
  readonly placed: (f: number) => { x: number; y: number; z: number };
  /** Of its probes, how many are inside something. */
  readonly hits: number;
}

function curveHome(way: HomeWay, s: PilotState, t0: number, playing: boolean, long: number, rush: number): Curve {
  const { at, world } = way;
  const { metre } = world;
  const start = { x: Math.cos(s.yaw) * s.speed * metre, y: s.climb * metre, z: Math.sin(s.yaw) * s.speed * metre };
  const meet = (sec: number): Place => at(playing ? t0 + sec : t0);
  const end = meet(long);
  const before = playing ? at(t0 + long - 0.1) : end;
  const speed = { x: (end.x - before.x) / 0.1, y: (end.y - before.y) / 0.1, z: (end.z - before.z) / 0.1 };
  const curve = (a: number, va: number, b: number, vb: number, f: number): number => {
    const [f2, f3] = [f * f, f * f * f];
    return a * (2 * f3 - 3 * f2 + 1) + va * long * (f3 - 2 * f2 + f) + b * (3 * f2 - 2 * f3) + vb * long * (f3 - f2);
  };
  const flat = (f: number) => ({ x: curve(s.x, start.x, end.x, speed.x, f), y: curve(s.y, start.y, end.y, speed.y, f), z: curve(s.z, start.z, end.z, speed.z, f) });
  // over the roofs, the viaducts and the hills between: as much higher as the worst of them asks
  const swell = (f: number): number => smooth(Math.min(f, 1 - f) / rush);
  let rise = 0;
  for (let i = 1; i < FLIGHT.probes; i += 1) {
    const f = i / FLIGHT.probes;
    const p = flat(f);
    const need = world.over(p.x, p.z) + FLIGHT.clear * metre - p.y;
    if (need > 0) rise = Math.max(rise, need / Math.max(0.6, swell(f)));
  }
  const placed = (f: number): { x: number; y: number; z: number } => {
    const p = flat(f);
    const y = Math.min(Math.max(world.ceiling, end.y, s.y), p.y + rise * swell(f));
    return { ...p, y: mix(Math.max(y, world.floor(p.x, p.z)), y, smooth((f - 0.8) / 0.2)) };
  };
  let hits = 0;
  for (let i = 1; i < 2 * FLIGHT.probes; i += 1) {
    const [p, q] = [placed(i / (2 * FLIGHT.probes)), placed(i / (2 * FLIGHT.probes) + 0.004)];
    if (!world.free(p.x, p.y, p.z, Math.hypot(q.x - p.x, q.z - p.z) > 1e-4 ? Math.atan2(q.z - p.z, q.x - p.x) : s.yaw)) hits += 1;
  }
  return { long, end, placed, hits };
}

/** Flies the curve: the hull points where it goes, leans in its turns, and ends as its route does. */
function follow(way: HomeWay, { long, end, placed }: Curve): Leg {
  const { at, world: { metre } } = way;
  const spec = PILOTS[way.kind];
  let gone = 0;
  return (now, dt, t) => {
    gone += dt;
    const f = Math.min(1, gone / long);
    if (f >= 1) { // its own place, at this very instant
      const p = at(t);
      return { state: { ...now, x: p.x, y: p.y, z: p.z, yaw: yawOf(p), pitch: p.pitch ?? 0, roll: p.roll ?? 0, down: false }, arrived: true };
    }
    if (dt <= 0) return { state: now, arrived: false };
    const p = placed(f);
    const h = 0.004;
    const [a, b] = [placed(Math.max(0, f - h)), placed(Math.min(1, f + h))];
    const span = (Math.min(1, f + h) - Math.max(0, f - h)) * long;
    const [vx, vy, vz] = [(b.x - a.x) / span / metre, (b.y - a.y) / span / metre, (b.z - a.z) / span / metre];
    const run = Math.hypot(vx, vz);
    // it points where it goes, turns no faster than it can, and ends as its route does
    const last = smooth((f - 0.65) / 0.35);
    const wish = run > 1.5 ? around(Math.atan2(vz, vx) - now.yaw) : 0;
    const own = clamp(wish * 2.5, -spec.turn * 1.8, spec.turn * 1.8) * dt;
    const left = Math.max(dt, (1 - f) * long);
    const yaw = now.yaw + mix(own, around(yawOf(end) - now.yaw) * Math.min(1, (3 * dt) / left), last);
    const turn = around(yaw - now.yaw) / dt;
    const lean = clamp(turn / spec.turn, -1.2, 1.2) * spec.bank * Math.min(1, run / 6);
    const tilt = way.level + clamp(vy / Math.max(1, spec.climb), -1.2, 1.2) * Math.abs(spec.nose);
    const soft = 1 - Math.exp(-3 * dt);
    const close = Math.min(1, (3 * dt) / left) * last;
    const roll = mix(now.roll + (lean - now.roll) * soft * (1 - last), end.roll ?? 0, close);
    const pitch = mix(now.pitch + (tilt - now.pitch) * soft * (1 - last), end.pitch ?? 0, close);
    return { state: { ...now, ...p, yaw, pitch, roll, speed: run, climb: vy, turn, down: false }, arrived: false };
  };
}

// ---- on the road and on the water -----------------------------------------------------------------------------------

/** Metres and seconds. `cells`, `sea`: the grids on which a way is sought on the ground and on the water, the fine one for a yard whose gate is narrow; `off`, `tight`: what a metre costs beside the street, and along a wall. */
const ROAD = { cells: [4, 1.8], sea: [8, 2.5], off: 2.6, tight: 1.8, most: [30_000, 8_000], ahead: 90, trail: 45, near: 7, merge: 2.5, stuck: 6, late: 40 } as const;

interface Course {
  readonly x: number[];
  readonly z: number[];
  /** Way from the start (plate units), and the time of the song at which the route is there. */
  readonly arc: number[];
  readonly time: number[];
}

/** The way through the free cells to the place where the route can be met soonest, or null. Dijkstra from the vehicle. */
function seek(way: HomeWay, s: PilotState, t0: number, playing: boolean, pace: number, size: number, most: number, nook: number): { points: [number, number][]; sec: number } | null {
  const { at, world, street } = way;
  const cell = size * world.metre;
  const key = (i: number, j: number): number => (i + 4096) * 8192 + j + 4096;
  const spot = (x: number, z: number): readonly [number, number] => [Math.round((x - s.x) / cell), Math.round((z - s.z) / cell)];
  const goals = new Map<number, number[]>();
  for (let sec = 0; sec <= (playing ? ROAD.ahead : 0); sec += 0.5) {
    const p = at(t0 + sec);
    const k = key(...spot(p.x, p.z));
    goals.set(k, [...(goals.get(k) ?? []), sec]);
  }
  interface Node { readonly i: number; readonly j: number; cost: number; far: number; from: Node | null; done: boolean }
  const nodes = new Map<number, Node>();
  const heap: { readonly cost: number; readonly node: Node }[] = [];
  const push = (cost: number, node: Node): void => {
    let n = heap.push({ cost, node }) - 1;
    while (n > 0) { const up = (n - 1) >> 1; if (heap[up]!.cost <= heap[n]!.cost) break; [heap[up], heap[n]] = [heap[n]!, heap[up]!]; n = up; }
  };
  const pop = (): Node => {
    const top = heap[0]!.node;
    const tail = heap.pop()!;
    if (heap.length > 0) {
      heap[0] = tail;
      for (let n = 0; ;) {
        let c = 2 * n + 1;
        if (c >= heap.length) break;
        if (c + 1 < heap.length && heap[c + 1]!.cost < heap[c]!.cost) c += 1;
        if (heap[n]!.cost <= heap[c]!.cost) break;
        [heap[c], heap[n]] = [heap[n]!, heap[c]!];
        n = c;
      }
    }
    return top;
  };
  const first: Node = { i: 0, j: 0, cost: 0, far: 0, from: null, done: false };
  nodes.set(key(0, 0), first);
  push(0, first);
  const shut = new Map<number, boolean>();
  const isShut = (i: number, j: number): boolean => {
    const k = key(i, j);
    let is = shut.get(k);
    if (is === undefined) shut.set(k, (is = !world.free(s.x + i * cell, s.y, s.z + j * cell)));
    return is;
  };
  const open = new Map<number, number>(); // the price of a cell, 0 when it is closed
  const price = (i: number, j: number): number => {
    const k = key(i, j);
    let p = open.get(k);
    if (p === undefined) {
      const [x, z] = [s.x + i * cell, s.z + j * cell];
      if (!goals.has(k) && isShut(i, j)) p = Math.hypot(i, j) <= nook ? 6 : 0;
      else {
        const tight = isShut(i + 1, j) || isShut(i - 1, j) || isShut(i, j + 1) || isShut(i, j - 1);
        p = (street && !street(x, z) ? ROAD.off : 1) * (tight ? ROAD.tight : 1);
      }
      open.set(k, p);
    }
    return p;
  };
  let best: { node: Node; sec: number } | null = null;
  let late: { node: Node; sec: number; by: number } | null = null; // a route that runs away: the place where it is least missed
  for (let n = 0; heap.length > 0 && n < most; n += 1) {
    const here = pop();
    if (here.done) continue;
    here.done = true;
    const least = Math.max(1.5, (here.far * cell) / pace);
    if ((here.cost * cell) / pace >= (best?.sec ?? ROAD.ahead * 1.5)) break;
    const sec = playing ? goals.get(key(here.i, here.j))?.find((g) => g >= least) : goals.has(key(here.i, here.j)) ? least : undefined;
    if (sec !== undefined && (!best || sec < best.sec)) best = { node: here, sec };
    const last = goals.get(key(here.i, here.j))?.at(-1);
    if (last !== undefined && (!late || least - last < late.by)) late = { node: here, sec: Math.max(1.5, last), by: least - last };
    for (let di = -1; di <= 1; di += 1) {
      for (let dj = -1; dj <= 1; dj += 1) {
        if (di === 0 && dj === 0) continue;
        const [i, j] = [here.i + di, here.j + dj];
        const p = price(i, j);
        if (p === 0 || (di !== 0 && dj !== 0 && (price(here.i + di, here.j) === 0 || price(here.i, here.j + dj) === 0))) continue;
        const step = Math.hypot(di, dj);
        const cost = here.cost + step * p;
        const k = key(i, j);
        const old = nodes.get(k);
        if (old && old.cost <= cost) continue;
        const node: Node = { i, j, cost, far: here.far + step, from: here, done: false };
        if (old) old.done = true;
        nodes.set(k, node);
        push(cost, node);
      }
    }
  }
  best ??= late;
  if (!best) return null;
  const points: [number, number][] = [];
  for (let q: Node | null = best.node; q; q = q.from) points.push([s.x + q.i * cell, s.z + q.j * cell]);
  return { points: points.reverse(), sec: best.sec };
}

/** Cuts the corners of a way laid on a grid. */
function round(points: readonly [number, number][]): [number, number][] {
  let out = [...points];
  for (let n = 0; n < 2; n += 1) {
    if (out.length < 3) break;
    const next: [number, number][] = [out[0]!];
    for (let i = 1; i < out.length; i += 1) {
      const [a, b] = [out[i - 1]!, out[i]!];
      next.push([mix(a[0], b[0], 0.25), mix(a[1], b[1], 0.25)], [mix(a[0], b[0], 0.75), mix(a[1], b[1], 0.75)]);
    }
    next.push(out[out.length - 1]!);
    out = next;
  }
  return out;
}

function courseOf(way: HomeWay, s: PilotState, t0: number, playing: boolean, pace: number): Course | null {
  let found: ReturnType<typeof seek> = null;
  for (const [i, size] of (PILOTS[way.kind].class === 'boat' ? ROAD.sea : ROAD.cells).entries()) found ??= seek(way, s, t0, playing, pace, size, ROAD.most[i]!, i * 2.3);
  if (!found) return null;
  const course: Course = { x: [], z: [], arc: [], time: [] };
  const add = (x: number, z: number, time: number): void => {
    const n = course.x.length;
    const step = n === 0 ? 0 : Math.hypot(x - course.x[n - 1]!, z - course.z[n - 1]!);
    course.x.push(x); course.z.push(z); course.arc.push(n === 0 ? 0 : course.arc[n - 1]! + step); course.time.push(time);
  };
  const { sec } = found;
  const meet = way.at(t0 + (playing ? sec : 0));
  for (const [x, z] of round(found.points.length > 1 ? found.points.slice(0, -1) : found.points)) add(x, z, 0);
  add(meet.x, meet.z, t0 + sec);
  const whole = course.arc[course.arc.length - 1]!;
  for (let i = 0; i < course.arc.length; i += 1) course.time[i] = t0 + (whole > 0 ? (course.arc[i]! / whole) * sec : sec);
  if (playing) for (let more = 0.5; more <= ROAD.trail; more += 0.5) { const p = way.at(t0 + sec + more); add(p.x, p.z, t0 + sec + more); }
  return course;
}

/** Value of `to` where `from` (rising) reaches `v`. */
function along(from: readonly number[], to: readonly number[], v: number): number {
  let [lo, hi] = [0, from.length - 1];
  if (v >= from[hi]!) return to[hi]!;
  while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (from[mid]! <= v) lo = mid; else hi = mid; }
  return mix(to[lo]!, to[hi]!, clamp((v - from[lo]!) / Math.max(1e-9, from[hi]! - from[lo]!), 0, 1));
}

function driveHome(way: HomeWay, s: PilotState, t0: number, playing: boolean): Leg {
  const { kind, at, world } = way;
  const spec = PILOTS[kind];
  const { metre } = world;
  const pace = spec.top * (spec.class === 'boat' ? 0.85 : 0.55) * metre;
  const course = courseOf(way, s, t0, playing, pace);
  const meets = course && playing ? course.time[course.time.length - 1]! - ROAD.trail : t0;
  let driver = s; // the vehicle as it is steered, before it slips into its place
  let done = 0; // the way behind it
  let gone = 0;
  let idle = 0;
  let back = 0; // until when it reverses, out of a corner
  let tries = 0;
  let slip: { from: number; long: number; turn: number } | null = null;
  return (_, dt, t) => {
    gone += dt;
    const clock = playing ? t : t0 + gone;
    const home = at(t);
    if (course) {
      const parts = Math.max(1, Math.ceil(dt / STEP));
      for (let i = 1; i <= parts; i += 1) driver = drive(kind, driver, steer(spec, course, driver, world, (done = passed(course, driver, done, metre)), clock - dt + (dt * i) / parts, metre, dt / parts, gone < back), dt / parts, world);
      const behind = along(course.time, course.arc, clock) - done;
      idle = Math.abs(driver.speed) < 0.5 && behind > 5 * metre ? idle + dt : 0;
      if (idle > 0.4 && gone > back + 1 && tries < 4) [back, tries] = [gone + 1.6 + 0.5 * tries, tries + 1];
    }
    const gap = Math.hypot(driver.x - home.x, driver.z - home.z) / metre;
    if (!slip && (!course || (gap < ROAD.near && clock >= meets - 1) || idle > ROAD.stuck || clock > meets + ROAD.late)) slip = { from: gone, long: clamp(gap / 12, ROAD.merge, 9), turn: around(yawOf(home) - driver.yaw) };
    if (!slip) return { state: driver, arrived: false };
    slip.turn += around(yawOf(home) - driver.yaw - slip.turn); // (the same way round to the end)
    const f = smooth((gone - slip.from) / slip.long);
    const [x, y, z] = [mix(driver.x, home.x, f), mix(driver.y, home.y, f), mix(driver.z, home.z, f)];
    return {
      state: { ...driver, x, y, z, yaw: driver.yaw + slip.turn * f, pitch: mix(driver.pitch, home.pitch ?? 0, f), roll: mix(driver.roll, home.roll ?? 0, f) },
      arrived: f >= 1,
    };
  };
}

/** How far along its course a vehicle is: the nearest point a little ahead of the last one. */
function passed(c: Course, s: PilotState, from: number, metre: number): number {
  let best = from;
  let least = Infinity;
  for (let a = from; a <= from + 14 * metre; a += metre) {
    const d = Math.hypot(along(c.arc, c.x, a) - s.x, along(c.arc, c.z, a) - s.z);
    if (d < least) [least, best] = [d, a];
  }
  return best;
}

/** The hands of the autopilot: the wheel toward the course ahead, the pedals to be where the course says at this instant. */
function steer(spec: PilotSpec, c: Course, s: PilotState, world: PilotGroundWorld, done: number, clock: number, metre: number, dt: number, back: boolean) {
  const aim = done + (4 + 0.45 * Math.abs(s.speed)) * metre;
  const [ax, az] = [along(c.arc, c.x, aim) - s.x, along(c.arc, c.z, aim) - s.z];
  const off = Math.hypot(ax, az) > 0.5 * metre ? around(Math.atan2(az, ax) - s.yaw) : 0;
  if (back) return { ...HANDS_OFF, gas: -0.7, steer: -Math.sign(off || 1) };
  const due = along(c.time, c.arc, clock);
  const flow = (along(c.time, c.arc, clock + 0.5) - due) / 0.5;
  let speed = clamp((flow + (due - done) / 2) / metre, 0, spec.top * 0.9);
  if (Math.abs(off) > 0.5) speed = Math.min(speed, Math.max(3.5, 9 * (1 - Math.abs(off) / 2)));
  const near = s.speed * 0.9 * metre;
  if (s.speed > 4 && !world.free(s.x + Math.cos(s.yaw) * near, s.y, s.z + Math.sin(s.yaw) * near)) speed = Math.min(speed, 4); // a wall or the bank right ahead
  const more = speed - s.speed;
  const gas = more > 0 ? Math.max(0.05, speed / spec.top) : more < -Math.max(1.5, spec.gain * 2.5 * dt) ? -1 : 0;
  return { ...HANDS_OFF, gas: more > 0.05 ? gas : Math.min(0, gas), steer: clamp(off * 2.2, -1, 1) };
}
