/**
 * The autopilot: takes a vehicle from where its driver left it back to its own route, and joins it there without a cut. What flies draws one curve to the
 * place its route will have when it arrives, over what stands between. What rolls or floats finds a way round the houses (streets first), drives it, and
 * slips into its own place as the route comes by; when no way is found it goes back the way it came, and as a last resort it is lifted over what shuts it
 * in, never through: under a bridge it first floats out below the deck, and in a place shut on all sides the picture goes dark while it is put back. Long
 * searches are spread over many pictures. A train finds its timetable again along its rails, at a distance from the others: it hurries when it is late and waits when it is early.
 * Pure but for its own state: the host gives the time of the song and the time gone by.
 */
import { drive, HANDS_OFF, PILOTS, type PilotInput, type PilotSpec, type PilotState } from './pilot';
import type { PilotGroundWorld } from './pilot-world';
import { safeRate, type RailLap } from './rail-queue';
import type { CabinKind, CabinPlace } from './ride-seats';

type Place = CabinPlace & { readonly pitch?: number; readonly roll?: number };

export interface HomeWay {
  readonly kind: CabinKind;
  /** The cabin on its own route. */
  readonly at: (t: number) => Place;
  readonly world: PilotGroundWorld;
  /** The lean of a plane that flies level. */
  readonly level: number;
  /** The rails: their lap, and the free way before (1) or behind (-1) the train at an instant of its timetable. */
  readonly rail?: { readonly lap: RailLap; readonly room: (way: number, sense: 1 | -1) => number };
  /** Where its driver took it, from its route on: the way back that surely exists. */
  readonly trail?: readonly (readonly [number, number])[];
  /** Asphalt: wheels prefer it. */
  readonly street?: (x: number, z: number) => boolean;
}

/** One instant of the way back. `arrived`: the vehicle is on its route again. */
export interface HomeStep {
  readonly state: PilotState;
  readonly arrived: boolean;
  /** How dark the picture is for who sits in it (0..1), while it is put back on its route. */
  readonly veil?: number;
}

/** The song has jumped when its time and the clock part by more than this (seconds). */
const JUMP = 0.6;
/** After so long without a picture (a page left for another one) the way home is sought again from where the vehicle is (seconds). */
const AWAY = 5;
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

  /** `dt`: how far a vehicle may move in one picture (bounded); `passed`: how long that picture really took. A picture of a second is slow, the song did not jump. */
  step(dt: number, t: number, playing: boolean, passed: number = dt): HomeStep {
    const went = t - this.last;
    const jumped = went < -1e-3 || went > AWAY || Math.abs(went - (playing ? passed : 0)) > JUMP;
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
/** A search done bit by bit: it stops for breath after each `BIT` of its places. */
type Search<T> = Generator<void, T, void>;
const BIT = 100;
/** Bits of a search done in one picture: one or two milliseconds of a computer. */
const BITS = 4;

/** Goes on with a search; its result once it is there. */
function goOn<T>(search: Search<T>, bits: number = BITS): { readonly found: T } | null {
  for (let n = 0; n < bits; n += 1) {
    const { done, value } = search.next();
    if (done) return { found: value };
  }
  return null;
}

function plan(way: HomeWay, s: PilotState, t: number, playing: boolean): Leg {
  const { class: kind } = PILOTS[way.kind];
  const { world } = way;
  if ((kind === 'road' || kind === 'boat') && s.y > world.floor(s.x, s.z) + world.metre) return lifted(way, s, t, playing); // the song jumped while it was in the air
  return kind === 'rail' ? catchUp(way, s, playing) : kind === 'road' || kind === 'boat' ? driveHome(way, s, t, playing) : flyHome(way, s, t, playing);
}

// ---- rails -----------------------------------------------------------------------------------------------------------

/** Rates are times the timetable: the fastest, backward (only while the song is paused), how fast they change, and how near the timetable is found again (s). */
const RAIL = { top: 2.6, back: 2.2, gain: 0.9, brake: 5, near: 0.004, step: 0.05, blocked: 2 } as const;

/** A late train hurries, an early one slows down or waits; both keep their distance from the others. The timetable goes round: a whole lap of delay is none. */
function catchUp({ rail }: HomeWay, s: PilotState, playing: boolean): Leg {
  const flow = playing ? 1 : 0;
  const patience = RAIL.blocked + ((s.way * 7.3) % 4); // (two trains nose to nose do not turn back together)
  let blocked = 0;
  let laps: number | null = null; // the turn of its timetable it takes up again: the nearest
  return (now, dt, t) => {
    let { way, speed } = now;
    const parts = Math.ceil(dt / RAIL.step);
    for (let i = 1; i <= parts; i += 1) {
      const d = dt / parts;
      const clock = playing ? t - dt + d * i : t;
      const cycle = rail?.lap.cycle ?? 0;
      let early = way - (playing ? clock - d : clock); // (before this step)
      if (cycle > 0 && (playing || laps === null)) laps = Math.round(early / cycle);
      early -= (laps ?? 0) * cycle;
      let want = clamp(flow - Math.sign(early) * Math.min(Math.abs(early), Math.sqrt(Math.abs(early))), playing ? 0 : -RAIL.back, RAIL.top);
      const sense = want < 0 ? -1 : 1;
      const room = rail && want !== 0 ? rail.room(way, sense) : Infinity;
      const most = rail && want !== 0 ? safeRate(rail.lap, sense > 0 ? way : way - 0.2, room) : Infinity;
      const held = most < Math.abs(want);
      if (held) want = sense * most;
      const change = (Math.abs(want) < Math.abs(speed) && held ? RAIL.brake : RAIL.gain) * d;
      speed += clamp(want - speed, -change, change);
      const next = Math.max(0, way + speed * d);
      if (rail && next !== way && Math.abs(rail.lap.pos(next) - rail.lap.pos(way)) > Math.max(0, rail.room(way, next > way ? 1 : -1))) speed = 0;
      else way = next;
      blocked = held && Math.abs(speed) < 0.02 ? blocked + d : 0;
      if (!playing && blocked > patience && cycle > 0) [laps, blocked] = [laps! + (early > 0 ? 1 : -1), 0]; // nobody moves while the song is paused: round by the other side
      const still = !rail?.lap.swings || !laps || rail.lap.pos(way + 0.05) === rail.lap.pos(way);
      if (!held && still && Math.abs(way - clock - (laps ?? 0) * cycle) < RAIL.near && Math.abs(speed - flow) < 0.06) return { state: { ...now, way: t, speed: flow }, arrived: true };
    }
    return { state: { ...now, way, speed }, arrived: false };
  };
}

// ---- in the air and under the water ---------------------------------------------------------------------------------

/** `probes`: at least so many places looked at on a curve, one every `every` metres, and in the trial flight every `look` seconds, more in the first `close` ones (a hull turns otherwise in long steps); `own`: from this share of the curve on, it is on its own route, whatever stands beside it, when something does;
 * `steep`: the fastest climb (m/s). */
const FLIGHT = { least: 3.5, most: 45, clear: 4, probes: [48, 400], every: 2, close: 4, look: [0.03, 0.2], own: 0.94, steep: 35 } as const;
/** Curves tried one after the other until one touches nothing: how much longer, and how soon it is at its full height. */
const TRIES = [[1, 0.25], [1.35, 0.25], [1, 0.12], [1.35, 0.12], [1.8, 0.2], [1.8, 0.08]] as const;
/**
 * No curve is free: a plane climbs first, what hovers beside a wall rises on the spot, and what hovers under a bridge comes out from under it. Seconds
 * at most, how far (m) it looks for open sky and how much of it it wants.
 */
const RISE = { most: 14, far: 60, sky: 40 } as const;
/** It flies on so long (seconds, in steps) while the curve from the place where it will be then is sought. */
const LEAD = { long: 0.5, step: 0.05 } as const;
/** Places looked at on a curve, and columns of sky, between two breaths of the search. */
const SIP = { curve: 80, sky: 8 } as const;

/**
 * One curve to the route, with the speed it has and the speed the route will have. It is sought bit by bit from the place where the craft will be in a moment,
 * known beforehand, and joined there. `hands`: how it flies until then; `risen`: seconds it has climbed already because no curve was free.
 */
function flyHome(way: HomeWay, s: PilotState, t0: number, playing: boolean, risen = 0, hands: (now: PilotState) => PilotInput = () => HANDS_OFF): Leg {
  const { kind, world, level } = way;
  const spec = PILOTS[kind];
  const hover = spec.class === 'hover';
  const path = [s];
  while (path.length <= LEAD.long / LEAD.step) path.push(drive(kind, path[path.length - 1]!, hands(path[path.length - 1]!), LEAD.step, world, level));
  const from = path[path.length - 1]!;
  const t1 = playing ? t0 + LEAD.long : t0;
  // (a plane on the ground that no longer rolls has a wall before it: it will not take off from there)
  const vain = risen >= RISE.most || (risen > 2 && from.down && !hover && Math.abs(from.speed) < 1);
  function* search(): Search<{ readonly curve: Curve; readonly out: number | null }> {
    const curve = yield* bestCurve(way, from, t1, playing);
    return { curve, out: curve.hits > 0 && !vain && hover ? yield* wayOut(world, from) : null };
  }
  const seeking = search();
  let then: { readonly found: { readonly curve: Curve; readonly out: number | null } } | null = null;
  let next: Leg | null = null;
  let gone = 0;
  const joined = (): Leg => {
    then ??= goOn(seeking, Infinity)!;
    const { curve, out } = then.found;
    if (curve.hits === 0) return follow(way, curve);
    if (vain) return hover || from.down || from.speed < 8 ? lifted(way, from, t1, playing) : follow(way, curve);
    const climb = (now: PilotState): PilotInput => ({ ...HANDS_OFF, lift: 1, gas: hover ? (now.speed > 2 ? -1 : 0) : now.down ? 1 : 0.3 });
    const leave = (now: PilotState): PilotInput => ({ ...HANDS_OFF, gas: Math.abs(around(out! - now.yaw)) < 0.5 ? 0.25 : 0, steer: clamp(around(out! - now.yaw) * 2, -1, 1) });
    return flyHome(way, from, t1, playing, risen + LEAD.long, out === null ? climb : leave);
  };
  return (now, dt, t) => {
    if (next) return next(now, dt, t);
    gone += dt;
    then ??= goOn(seeking, Math.ceil(BITS * Math.max(1, dt * 60))); // (as much of each second, however slow the pictures are)
    if (gone < LEAD.long) return { state: between(path, gone / LEAD.step), arrived: false };
    next = joined();
    return next(from, gone - LEAD.long, t);
  };
}

/** A place on a flight known step by step. */
function between(path: readonly PilotState[], at: number): PilotState {
  const i = Math.min(path.length - 2, Math.floor(at));
  const [a, b, f] = [path[i]!, path[i + 1]!, at - i];
  return {
    ...b, x: mix(a.x, b.x, f), y: mix(a.y, b.y, f), z: mix(a.z, b.z, f), yaw: a.yaw + around(b.yaw - a.yaw) * f, pitch: mix(a.pitch, b.pitch, f), roll: mix(a.roll, b.roll, f),
    speed: mix(a.speed, b.speed, f), climb: mix(a.climb, b.climb, f), turn: mix(a.turn, b.turn, f),
  };
}

/** Of several curves, the first that touches nothing; else the one that touches least. */
function* bestCurve(way: HomeWay, s: PilotState, t0: number, playing: boolean): Search<Curve> {
  const { at, world: { metre } } = way;
  const spec = PILOTS[way.kind];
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
  let found = yield* curveHome(way, s, t0, playing, long, TRIES[0][1]);
  for (const [more, rush] of TRIES.slice(1)) {
    if (found.hits === 0) break;
    const other = yield* curveHome(way, s, t0, playing, long * more, rush);
    if (other.hits < found.hits) found = other;
  }
  return found;
}

/** The heading to the nearest open sky; null: it is overhead already, or nowhere near. */
function* wayOut(world: PilotGroundWorld, s: PilotState): Search<number | null> {
  const { metre } = world;
  const open = (x: number, z: number): boolean => {
    for (let up = 0; up <= RISE.sky; up += 3) if (!world.free(x, s.y + up * metre, z, s.yaw)) return false;
    return true;
  };
  if (open(s.x, s.z)) return null;
  const ways = Array.from({ length: 16 }, (_, i) => s.yaw + (i * Math.PI) / 8);
  for (let far = 4; far <= RISE.far && ways.length > 0; far += 4) {
    for (let i = ways.length - 1; i >= 0; i -= 1) {
      if (i % SIP.sky === 0) yield;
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
  /** Of its probes, how many are inside something, or climb like a rocket. */
  readonly hits: number;
}

function* curveHome(way: HomeWay, s: PilotState, t0: number, playing: boolean, long: number, rush: number): Search<Curve> {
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
  const probes = Math.round(clamp(Math.hypot(end.x - s.x, end.y - s.y, end.z - s.z) / metre / FLIGHT.every, ...FLIGHT.probes));
  let rise = 0;
  for (let i = 1; i < probes; i += 1) {
    if (i % SIP.curve === 0) yield;
    const f = i / probes;
    const p = flat(f);
    const need = world.over(p.x, p.z) + FLIGHT.clear * metre - p.y;
    if (need > 0) rise = Math.max(rise, need / Math.max(0.6, swell(f)));
  }
  const placed = (f: number): { x: number; y: number; z: number } => {
    const p = flat(f);
    const y = Math.min(Math.max(world.ceiling, end.y, s.y), p.y + rise * swell(f));
    return { ...p, y: mix(Math.max(y, world.floor(p.x, p.z)), y, smooth((f - 0.8) / 0.2)) };
  };
  // flown once in thought, for a hull that turns sweeps more than its line
  let hits = 0;
  const own = world.clear(end.x, end.y, end.z, yawOf(end)) ? 1 : FLIGHT.own;
  const trial = follow(way, { long, end, placed, hits });
  let now = s;
  for (let sec = 0, dt = 0, n = 1; sec < long * own; sec += dt, n += 1) {
    if (n % SIP.curve === 0) yield;
    dt = Math.min(long / probes, FLIGHT.look[sec < FLIGHT.close ? 0 : 1]); // (closer looks at the start, between the walls)
    const { y } = now;
    now = trial(now, dt, t0).state;
    const steep = Math.abs(now.y - y) / dt / metre > Math.max(FLIGHT.steep, 3 * PILOTS[way.kind].climb);
    if (steep || !world.clear(now.x, now.y, now.z, now.yaw)) hits += 1;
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

/** Metres and seconds. `cells`, `sea`: the grids on which a way is sought on the ground and on the water, the fine one for a yard whose gate is narrow; `off`, `tight`: what a metre costs beside the street, and along a wall; `retrace`: looks for a way after so
 * many metres back along its own trail, then so many times farther; `rolled`: at most so far while it thinks. */
const ROAD = { cells: [4, 1.8], sea: [8, 2.5], off: 2.6, tight: 1.8, most: [30_000, 8_000], seaMost: [12_000, 6_000], ahead: 90, trail: 45, near: 7, merge: 2.5, stuck: 5, vain: 13, late: 30, merging: 25, retrace: [15, 4], rolled: 60 } as const;

interface Course {
  readonly x: number[];
  readonly z: number[];
  /** Way from the start (plate units), and the time of the song at which the route is there. */
  readonly arc: number[];
  readonly time: number[];
}

interface Found { readonly points: [number, number][]; readonly sec: number }

/** The way through the free cells to the place where the route can be met soonest, or null. Dijkstra from the vehicle. */
function* seek(way: HomeWay, s: PilotState, t0: number, playing: boolean, pace: number, size: number, most: number, nook: number, from: readonly [number, number] = [s.x, s.z], head = 0): Search<Found | null> {
  const { at, world, street } = way;
  const cell = size * world.metre;
  const key = (i: number, j: number): number => (i + 4096) * 8192 + j + 4096;
  const spot = (x: number, z: number): readonly [number, number] => [Math.round((x - from[0]) / cell), Math.round((z - from[1]) / cell)];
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
  const first: Node = { i: 0, j: 0, cost: head / cell, far: head / cell, from: null, done: false };
  nodes.set(key(0, 0), first);
  push(head / cell, first);
  const shut = new Map<number, boolean>();
  const isShut = (i: number, j: number): boolean => {
    const k = key(i, j);
    let is = shut.get(k);
    if (is === undefined) shut.set(k, (is = !world.free(from[0] + i * cell, s.y, from[1] + j * cell)));
    return is;
  };
  const open = new Map<number, number>(); // the price of a cell, 0 when it is closed
  const price = (i: number, j: number): number => {
    const k = key(i, j);
    let p = open.get(k);
    if (p === undefined) {
      const [x, z] = [from[0] + i * cell, from[1] + j * cell];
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
    if (n % BIT === BIT - 1) yield;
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
  for (let q: Node | null = best.node; q; q = q.from) points.push([from[0] + q.i * cell, from[1] + q.j * cell]);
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

/** From here, or back along the way it came to the first place from which the route can be reached. `again`: the way it came first. */
function* wayHome(way: HomeWay, s: PilotState, t0: number, playing: boolean, pace: number, again: boolean): Search<Found | null> {
  const { world } = way;
  const [cells, most] = PILOTS[way.kind].class === 'boat' ? [ROAD.sea, ROAD.seaMost] : [ROAD.cells, ROAD.most];
  function* look(from: readonly [number, number], head: number): Search<Found | null> {
    for (const [i, size] of cells.entries()) {
      const found = yield* seek(way, s, t0, playing, pace, size, most[i]!, i * 2.3, from, head);
      if (found) return found;
    }
    return null;
  }
  function* retrace(): Search<Found | null> {
    const behind: [number, number][] = [[s.x, s.z]];
    let long = 0;
    let due = ROAD.retrace[0] * world.metre;
    const trail = way.trail ?? [];
    for (let i = trail.length - 1; i >= 0; i -= 1) {
      const [x, z] = trail[i]!;
      if (!world.free(x, s.y, z, s.yaw)) return null; // a house was built on it since
      const last = behind[behind.length - 1]!;
      long += Math.hypot(x - last[0], z - last[1]);
      behind.push([x, z]);
      if (long < due && i > 0) continue;
      due = long * ROAD.retrace[1];
      const on = yield* look([x, z], long);
      if (on) return { points: [...behind, ...on.points.slice(1)], sec: on.sec };
    }
    return null;
  }
  const here = [s.x, s.z] as const;
  return again ? ((yield* retrace()) ?? (yield* look(here, 0))) : ((yield* look(here, 0)) ?? (yield* retrace()));
}

/** The points of a way with the times at which it is there. `late`: seconds gone by while it was sought; the vehicle has rolled a little since. */
function courseOf({ points, sec }: Found, way: HomeWay, s: PilotState, t0: number, playing: boolean, late: number): Course {
  const { metre } = way.world;
  let first = 0;
  if (late > 0) { // takes it up where it is nearest
    let long = 0;
    let least = Infinity;
    for (let i = 0; i < points.length - 1 && long < ROAD.rolled * metre; i += 1) {
      const [x, z] = points[i]!;
      const far = Math.hypot(x - s.x, z - s.z);
      if (far < least && open(way.world, s, { x, y: s.y, z })) [least, first] = [far, i];
      long += Math.hypot(points[i + 1]![0] - x, points[i + 1]![1] - z);
    }
  }
  const left: [number, number][] = late > 0 ? [[s.x, s.z], ...points.slice(first + 1)] : points;
  const course: Course = { x: [], z: [], arc: [], time: [] };
  const add = (x: number, z: number, time: number): void => {
    const n = course.x.length;
    const step = n === 0 ? 0 : Math.hypot(x - course.x[n - 1]!, z - course.z[n - 1]!);
    course.x.push(x); course.z.push(z); course.arc.push(n === 0 ? 0 : course.arc[n - 1]! + step); course.time.push(time);
  };
  const meet = way.at(t0 + (playing ? sec : 0));
  const [from, takes] = playing ? [t0 + late, Math.max(1, sec - late)] : [t0, sec];
  for (const [x, z] of round(left.length > 1 ? left.slice(0, -1) : left)) add(x, z, 0);
  add(meet.x, meet.z, 0);
  const whole = course.arc[course.arc.length - 1]!;
  for (let i = 0; i < course.arc.length; i += 1) course.time[i] = from + (whole > 0 ? (course.arc[i]! / whole) * takes : takes);
  if (playing) for (let more = 0.5; more <= ROAD.trail; more += 0.5) { const p = way.at(t0 + sec + more); add(p.x, p.z, from + takes + more); }
  return course;
}

/** Value of `to` where `from` (rising) reaches `v`. */
function along(from: readonly number[], to: readonly number[], v: number): number {
  let [lo, hi] = [0, from.length - 1];
  if (v >= from[hi]!) return to[hi]!;
  while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (from[mid]! <= v) lo = mid; else hi = mid; }
  return mix(to[lo]!, to[hi]!, clamp((v - from[lo]!) / Math.max(1e-9, from[hi]! - from[lo]!), 0, 1));
}

/** `tried`: the ways it took in vain; `hopped`: it was lifted out of a shut place already. */
function driveHome(way: HomeWay, s: PilotState, t0: number, playing: boolean, tried = 0, hopped = false): Leg {
  const spec = PILOTS[way.kind];
  if (tried >= 2) return lifted(way, s, t0, playing, hopped);
  const search = wayHome(way, s, t0, playing, spec.top * (spec.class === 'boat' ? 0.85 : 0.55) * way.world.metre, tried > 0);
  const known = (now: PilotState, found: Found | null, t: number, late: number): Leg => (found ? drivenHome(way, now, courseOf(found, way, now, t0, playing, late), playing ? t : t0, playing, tried, hopped) : lifted(way, now, t, playing, hopped));
  const soon = goOn(search);
  if (soon) return known(s, soon.found, t0, 0);
  let next: Leg | null = null;
  let gone = 0;
  return (now, dt, t) => { // it slows down while the way is sought
    if (next) return next(now, dt, t);
    gone += dt;
    const state = drive(way.kind, now, { ...HANDS_OFF, brake: true }, dt, way.world);
    const then = goOn(search);
    if (then) next = known(state, then.found, t, gone);
    return { state, arrived: false };
  };
}

/** Drives the course, and slips into its place on the route. */
function drivenHome(way: HomeWay, s: PilotState, course: Course, t0: number, playing: boolean, tried: number, hopped: boolean): Leg {
  const { kind, at, world } = way;
  const spec = PILOTS[kind];
  const { metre } = world;
  const meets = course.time[course.time.length - 1]! - (playing ? ROAD.trail : 0);
  let driver = s; // the vehicle as it is steered, before it slips into its place
  let done = 0; // the way behind it
  let gone = 0;
  let idle = 0;
  let back = 0; // until when it reverses, out of a corner
  let tries = 0;
  let best = { way: 0, at: 0 }; // how far it came, and when
  let slip: { from: number; done: number; long: number; turn: number } | null = null;
  let next: Leg | null = null;
  return (now, dt, t) => {
    if (next) return next(now, dt, t);
    gone += dt;
    const clock = playing ? t : t0 + gone;
    const home = at(t);
    const parts = Math.max(1, Math.ceil(dt / STEP));
    for (let i = 1; i <= parts; i += 1) driver = drive(kind, driver, steer(spec, course, driver, world, (done = passed(course, driver, done, metre)), clock - dt + (dt * i) / parts, metre, dt / parts, gone < back), dt / parts, world);
    const behind = along(course.time, course.arc, clock) - done;
    idle = Math.abs(driver.speed) < 0.5 && behind > 5 * metre ? idle + dt : 0;
    if (done > best.way + 2 * metre) best = { way: done, at: gone };
    if (idle > 0.4 && gone > back + 1 && tries < 4) [back, tries] = [gone + 1.6 + 0.5 * tries, tries + 1];
    if (!slip && Math.hypot(driver.x - home.x, driver.z - home.z) < ROAD.near * metre && (!playing || clock >= meets - 1) && open(world, driver, home)) slip = { from: gone, done: 0, long: ROAD.merge, turn: around(yawOf(home) - driver.yaw) };
    if (!slip) {
      if (idle > ROAD.stuck || (behind > 5 * metre && gone - best.at > ROAD.vain) || clock > meets + ROAD.late) next = driveHome(way, driver, t, playing, tried + 1, hopped); // that way is shut: another one
      return { state: driver, arrived: false };
    }
    slip.turn += around(yawOf(home) - driver.yaw - slip.turn); // (the same way round to the end)
    const placed = (f: number): PilotState => ({
      ...driver, x: mix(driver.x, home.x, f), y: mix(driver.y, home.y, f), z: mix(driver.z, home.z, f), yaw: driver.yaw + slip!.turn * f, pitch: mix(driver.pitch, home.pitch ?? 0, f), roll: mix(driver.roll, home.roll ?? 0, f),
    });
    // it draws nearer to its place, and holds back while a corner stands between the two
    const nearer = placed(smooth((slip.done + dt) / slip.long));
    const own = !world.clear(home.x, home.y, home.z, yawOf(home));
    slip.done = own || world.clear(nearer.x, nearer.y, nearer.z, nearer.yaw) ? slip.done + dt : Math.max(0, slip.done - dt);
    const f = smooth(slip.done / slip.long);
    const state = placed(f);
    if (gone - slip.from > ROAD.merging && f < 1) next = driveHome(way, state, t, playing, tried + 1, hopped);
    return { state, arrived: f >= 1 };
  };
}

/** Nothing stands on the straight line between two places. */
function open(world: PilotGroundWorld, a: { readonly x: number; readonly y: number; readonly z: number }, b: { readonly x: number; readonly y: number; readonly z: number }, aloft = false): boolean {
  const parts = Math.ceil(Math.hypot(b.x - a.x, b.z - a.z) / world.metre);
  for (let i = 1; i < parts; i += 1) if (!(aloft ? world.afloat : world.clear)(mix(a.x, b.x, i / parts), mix(a.y, b.y, i / parts), mix(a.z, b.z, i / parts))) return false;
  return true;
}

// ---- when every way is shut -----------------------------------------------------------------------------------------

/** Metres and seconds: over the roofs, metres a second up and across, and how long it tries to roll out from under a bridge, and hangs in the air at most for a bare place on its route. */
const LIFT = { clear: 3, up: 9, across: 14, tries: 7, hang: 12, probes: 48 } as const;
/** Below a deck: metres between the places and the heights looked at, the highest, metres a second up and across. */
const LOW = { cell: 1, step: 1, high: 40, up: 3, across: 6 } as const;
/** Seconds to shut the eyes, and to keep them shut. */
const VEIL = { shut: 0.45, dark: 0.2 } as const;
/** Metres: from where to where it looks for a place to come down, how far one is from another that led nowhere, and how many it tries. */
const HOP = { from: 8, to: 80, apart: 14, tries: 5 } as const;

/** The nearest place in a straight line with nothing hanging above it. */
function bareSpot(world: PilotGroundWorld, s: PilotState): { x: number; z: number } | null {
  for (let far = 1; far <= RISE.far; far += 1) {
    for (let i = 0; i < 24; i += 1) {
      const a = s.yaw + (i * Math.PI) / 12;
      const to = { x: s.x + Math.cos(a) * far * world.metre, y: s.y, z: s.z + Math.sin(a) * far * world.metre };
      if (world.sky(to.x, to.z) && world.free(to.x, s.y, to.z, a) && open(world, s, to)) return to;
    }
  }
  return null;
}

/** Below a deck, over the walls round it: the way to a place with nothing above, at one height. The lowest that is open. */
function* lowWay(world: PilotGroundWorld, s: PilotState): Search<{ readonly y: number; readonly points: [number, number][] } | null> {
  const cell = LOW.cell * world.metre;
  const most = Math.ceil(RISE.far / LOW.cell);
  const wide = 2 * most + 1;
  for (let up = 0; up <= LOW.high; up += LOW.step) {
    const y = s.y + up * world.metre;
    if (!world.afloat(s.x, y, s.z, s.yaw)) return null; // the deck, right above
    const from = new Int32Array(wide * wide).fill(-1);
    const middle = most * wide + most;
    from[middle] = middle;
    const line = [middle];
    for (let n = 0; n < line.length; n += 1) {
      if (n % BIT === BIT - 1) yield;
      const k = line[n]!;
      const [i, j] = [k % wide, Math.floor(k / wide)];
      const spot = (c: number): [number, number] => [s.x + ((c % wide) - most) * cell, s.z + (Math.floor(c / wide) - most) * cell];
      if (world.sky(...spot(k))) {
        const points: [number, number][] = [spot(k)];
        for (let q = k; q !== middle; q = from[q]!) points.push(spot(from[q]!));
        points.reverse();
        const soft = round(points);
        return { y, points: soft.every(([x, z], c) => c === 0 || open(world, { x: soft[c - 1]![0], y, z: soft[c - 1]![1] }, { x, y, z }, true)) ? soft : points };
      }
      for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]] as const) {
        if (i + di < 0 || i + di >= wide || j + dj < 0 || j + dj >= wide) continue;
        const to = k + di + dj * wide;
        if (from[to] !== -1) continue;
        const [x, z] = spot(to);
        from[to] = world.afloat(x, y, z, s.yaw) ? k : -2;
        if (from[to] === k) line.push(to);
      }
    }
  }
  return null;
}

/** Floats out from under a bridge, then goes up from there. */
function floated(way: HomeWay, s: PilotState, playing: boolean, hopped: boolean): Leg {
  const { world } = way;
  const search = lowWay(world, s);
  let next: Leg | null = null;
  return (now, dt, t) => {
    if (next) return next(now, dt, t);
    const then = goOn(search);
    if (then) next = then.found ? glide(then.found) : veiled(way, playing);
    return { state: { ...now, speed: 0 }, arrived: false };
  };
  function glide({ y, points }: { readonly y: number; readonly points: readonly [number, number][] }): Leg {
    const arc = [0];
    for (let i = 1; i < points.length; i += 1) arc.push(arc[i - 1]! + Math.hypot(points[i]![0] - points[i - 1]![0], points[i]![1] - points[i - 1]![1]));
    const [xs, zs] = [points.map((p) => p[0]), points.map((p) => p[1])];
    const long = arc[arc.length - 1]!;
    const up = Math.max(0.8, (y - s.y) / world.metre / LOW.up);
    const across = Math.max(1.5, long / world.metre / LOW.across);
    let gone = 0;
    let on: Leg | null = null;
    return (now, dt, t) => {
      if (on) return on(now, dt, t);
      gone += dt;
      const f = smooth((gone - up) / across) * long;
      const [x, z] = [along(arc, xs, f), along(arc, zs, f)];
      const flat = 1 - smooth(gone / up);
      const state = { ...now, x, y: mix(s.y, y, smooth(gone / up)), z, pitch: s.pitch * flat, roll: s.roll * flat, speed: 0, climb: 0, turn: 0, down: false };
      if (gone >= up + across) on = lifted(way, state, t, playing, hopped);
      return { state, arrived: false };
    };
  }
}

/** Shut in on all sides and from above: the eyes close, and open on its route. */
function veiled({ at }: HomeWay, playing: boolean): Leg {
  let gone = 0;
  return (now, dt, t) => {
    gone += dt;
    const veil = smooth(gone < VEIL.shut ? gone / VEIL.shut : 1 - (gone - VEIL.shut - VEIL.dark) / VEIL.shut);
    if (gone < VEIL.shut + VEIL.dark / 2) return { state: { ...now, speed: 0 }, arrived: false, veil };
    const p = at(t);
    return { state: { ...now, x: p.x, y: p.y, z: p.z, yaw: yawOf(p), pitch: p.pitch ?? 0, roll: p.roll ?? 0, speed: 0, climb: 0, turn: 0, down: !playing }, arrived: gone >= 2 * VEIL.shut + VEIL.dark, veil };
  };
}

/** The nearest open place beyond the walls from which wheels or a hull find their route. */
function* landing(way: HomeWay, s: PilotState, t0: number, playing: boolean): Search<Place | null> {
  const { world, street } = way;
  const { metre } = world;
  const vain: [number, number][] = [];
  for (const paved of street ? [true, false] : [false]) {
    for (let far = HOP.from; far <= HOP.to; far += 4) {
      yield;
      for (let i = 0; i < 24; i += 1) {
        const a = s.yaw + (i * Math.PI) / 12;
        const [x, z] = [s.x + Math.cos(a) * far * metre, s.z + Math.sin(a) * far * metre];
        const y = world.floor(x, z);
        if ((paved && !street!(x, z)) || !world.sky(x, z) || !world.free(x, y, z, a) || vain.some((v) => Math.hypot(v[0] - x, v[1] - z) < HOP.apart * metre)) continue;
        const found = yield* wayHome({ ...way, trail: undefined }, { ...s, x, y, z, yaw: a, speed: 0 }, t0, playing, PILOTS[way.kind].top * 0.55 * metre, false);
        if (found) {
          const [bx, bz] = found.points[Math.min(2, found.points.length - 1)]!; // it lands with its nose to its way
          const on = Math.hypot(bx - x, bz - z) > 0.1 * metre ? Math.atan2(bz - z, bx - x) : a;
          return { x, y, z, hx: Math.cos(on), hz: Math.sin(on) };
        }
        vain.push([x, z]);
        if (vain.length >= HOP.tries) return null;
      }
    }
  }
  return null;
}

/** The last resort: straight up from where it is shut in and over the walls. Wheels and hulls come down at the nearest place from which they find their
 * way, everything else, or when there is none, on its own route. Under a bridge it comes out from under it first. */
function lifted(way: HomeWay, s: PilotState, t0: number, playing: boolean, hopped = false): Leg {
  const { kind, at, world, level } = way;
  const { metre } = world;
  const roofed = !world.sky(s.x, s.z);
  const aloft = s.y > world.floor(s.x, s.z) + metre;
  if (roofed && aloft) return floated(way, s, playing, hopped);
  if (roofed || Math.abs(s.speed) > 1) { // it stops first
    const out = roofed ? bareSpot(world, s) : null;
    let next: Leg | null = null;
    let gone = 0;
    return (now, dt, t) => {
      if (next) return next(now, dt, t);
      gone += dt;
      const off = out ? around(Math.atan2(out.z - now.z, out.x - now.x) - now.yaw) : 0;
      // under a bridge: out to the nearest open place, backward when that is behind it
      const hands = !out || world.sky(now.x, now.z) ? { ...HANDS_OFF, gas: now.speed > 0.5 ? -0.5 : 0, brake: true }
        : Math.abs(off) < Math.PI / 2 ? { ...HANDS_OFF, gas: 0.12, steer: clamp(off * 2, -1, 1) } : { ...HANDS_OFF, gas: -0.3, steer: clamp(-around(off + Math.PI) * 2, -1, 1) };
      const state = drive(kind, now, hands, dt, world, level);
      const slow = Math.abs(state.speed) <= 1;
      const under = !world.sky(state.x, state.z);
      if (slow && !under) next = lifted(way, { ...state, speed: 0 }, t, playing, hopped);
      else if (under && gone > (out ? LIFT.tries : 0) && (slow || gone > 2 * LIFT.tries)) next = floated(way, { ...state, speed: 0 }, playing, hopped); // no way out on its wheels
      return { state, arrived: false };
    };
  }
  const { class: rolls } = PILOTS[kind];
  if (hopped || (rolls !== 'road' && rolls !== 'boat')) return over(way, s, playing, (sec) => at(playing ? t0 + sec : t0));
  const search = landing(way, s, t0, playing);
  let next: Leg | null = null;
  return (now, dt, t) => {
    if (next) return next(now, dt, t);
    const then = goOn(search);
    if (then) next = then.found ? over(way, now, false, () => then.found!, (state, at1) => driveHome(way, state, at1, playing, 0, true)) : lifted(way, now, t, playing, true);
    return { state: { ...now, speed: 0 }, arrived: false };
  };
}

/** Up, across over all there is, and down on a place that may move (`home`: where it is so many seconds from now), then on with `after`; without one it is home. */
function over(way: HomeWay, s: PilotState, playing: boolean, home: (sec: number) => Place, after?: (state: PilotState, t: number) => Leg): Leg {
  const { world } = way;
  const { metre } = world;
  let gone = 0;
  let next: Leg | null = null;
  const target = home(0);
  const least = clamp(Math.hypot(target.x - s.x, target.z - s.z) / metre / LIFT.across, 4, 60);
  /** The line it takes over the ground, and the height that clears all there is under it. */
  const height = (up: number, across: number): number => {
    let top = Math.max(world.over(s.x, s.z), s.y);
    for (let i = 0; i <= LIFT.probes; i += 1) {
      const f = i / LIFT.probes;
      const p = home(up + f * across);
      top = Math.max(top, world.over(mix(s.x, p.x, smooth(f)), mix(s.z, p.z, smooth(f))));
    }
    return top + LIFT.clear * metre;
  };
  const up = clamp((height(3, least) - s.y) / metre / LIFT.up, 1.5, 8);
  let across = least;
  if (playing) for (;; across += 1) { // down on a stretch of its route with nothing above it
    if (across > least + LIFT.hang) return veiled(way, playing); // nobody wants to hang in the air for a minute
    let bare = true;
    for (let sec = 0; sec <= up && bare; sec += 0.25) { const p = home(up + across + sec); bare = world.sky(p.x, p.z); }
    if (bare) break;
  }
  const high = height(up, across);
  const turn0 = s.yaw;
  let turn = around(yawOf(home(up + across)) - turn0);
  return (now, dt, t) => {
    if (next) return next(now, dt, t);
    gone += dt;
    const p = after ? target : way.at(t);
    if (gone >= 2 * up + across) {
      const state = { ...now, x: p.x, y: p.y, z: p.z, yaw: yawOf(p), pitch: p.pitch ?? 0, roll: p.roll ?? 0, speed: 0, climb: 0, turn: 0, down: true };
      next = after?.(state, t) ?? null;
      return { state, arrived: !after };
    }
    const f = smooth((gone - up) / across);
    const down = smooth((gone - up - across) / up);
    turn += around(yawOf(p) - turn0 - turn) * f;
    const [x, z] = [mix(s.x, p.x, f), mix(s.z, p.z, f)];
    const y = down > 0 ? mix(high, p.y, down) : mix(s.y, high, smooth(gone / up));
    const flat = 1 - smooth(gone / up);
    return { state: { ...now, x, y, z, yaw: turn0 + turn * f, pitch: s.pitch * flat + (p.pitch ?? 0) * down, roll: s.roll * flat + (p.roll ?? 0) * down, speed: dt > 0 ? Math.hypot(x - now.x, z - now.z) / dt / metre : now.speed, climb: 0, turn: 0, down: false }, arrived: false };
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
