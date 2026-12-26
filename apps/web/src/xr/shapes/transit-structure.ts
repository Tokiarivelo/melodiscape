/**
 * The fixed part of the transit as one geometry: elevated metro (box deck on plate girders, ballasted track with real rail
 * sections, live rail, handrails, portal piers), its stations under a glazed vault, and the cable car (lattice towers with a
 * cross arm, sheave trains, two ropes, a terminal with its bull wheel at each end).
 *
 * Proportions read from photos (docs/improvements/i51-realistic-objects.md): 1 transit unit is 40 m for the metro (a car is 0.3 = 12 m) and
 * 20 m for the cable car (a cabin is 0.125 = 2.55 m). Widths and heights follow the scale of the city, lengths along a line do not.
 */
import type { BufferGeometry } from 'three';
import { DEFAULT_RAIL, type RailSpec } from '@/engine/city';
import {
  BALLAST_TOP,
  cablePoint,
  cableTurn,
  ropeTop,
  LOOP_HALF_WIDTH,
  loopFrame,
  METRO_HALF_WIDTH,
  PLATFORM_TOP,
  RAIL_TOP,
  STATION_LENGTH,
  TRACK_OFFSET,
  type CableCar,
  type LoopLine,
  type RailLine,
} from '@/engine/transit';
import { finish, rect, SolidBuilder, type Finish, type P3, type PathFrame } from './solid-builder';
import { LINE_COLOR, loopSamples } from './transit-geometry';

const CONCRETE = finish('#a9a8a2', 'stone');
const CONCRETE_PALE = finish('#bdbbb3', 'stone');
const CONCRETE_DARK = finish('#7f7e7a', 'stone');
const BALLAST = finish('#6f6a62', 'stone');
const SLEEPER = finish('#8d8a83', 'stone');
const RAIL_SIDE = finish('#5b4638', 'cast');
const RAIL_HEAD = finish('#c9ccce', 'chrome');
const CLIP = finish('#3a3633', 'cast');
const LIVE_COVER = finish('#b08a4e', 'wood');
const GIRDER = finish('#4f6467', 'cast');
const GALVANISED = finish('#a4a9ac', 'steel');
const DARK_STEEL = finish('#3d4246', 'cast');
const PAVING = [finish('#9b9a95', 'stone'), finish('#a5a49e', 'stone'), finish('#93928d', 'stone')] as const;
const EDGE = finish('#c9c7c0', 'stone');
const TACTILE = finish('#e0b416', 'plain');
const PANE = finish('#9fb4bc', 'glass');
const TUBE_LIGHT = finish('#fff3d6', 'lamp');
const WOOD = finish('#8a5d36', 'wood');
const SIGN = finish('#14181c', 'paint');
const AMBER = finish('#ffb43a', 'screen');
const PYLON = finish('#b9bcb8', 'cast');
const ROPE = finish('#5a5e62', 'steel');
const RUBBER = finish('#1f2123', 'rubber');
const RED = finish('#b8322a', 'paint');
const WHITE = finish('#e6e6e2', 'paint');

/** Height of the deck, girders and cap beam under the rail bed (transit units). */
const DECK = 0.016;
const GIRDER_DEPTH = 0.03;
const CAP = 0.022;

/** A metro line or a loop seen the same way: places along it by arc length, and the path of a stretch. */
interface Track {
  readonly id: RailLine['id'];
  readonly height: number;
  readonly from: number;
  readonly to: number;
  /** Half width of the deck. */
  readonly half: number;
  /** Middle of each track, across the line. */
  readonly tracks: readonly number[];
  readonly closed: boolean;
  readonly stations: readonly number[];
  readonly pillars: readonly number[];
  /** Middle of the columns, and edge and back of the platforms, across the line. */
  readonly column: number;
  readonly platform: readonly [number, number];
  readonly at: (s: number) => PathFrame;
  readonly path: (s0: number, s1: number) => PathFrame[];
}

function lineTrack(line: RailLine): Track {
  const at = (s: number): PathFrame => (line.axis === 'x' ? { x: s, z: line.at, tx: 1, tz: 0, nx: 0, nz: 1 } : { x: line.at, z: s, tx: 0, tz: 1, nx: 1, nz: 0 });
  return { id: line.id, height: line.height, from: line.from, to: line.to, half: METRO_HALF_WIDTH, tracks: [-TRACK_OFFSET, TRACK_OFFSET], closed: false, stations: line.stations, pillars: line.pillars, column: 0.17, platform: [0.11, 0.215], at, path: (a, b) => [at(a), at(b)] };
}

function loopTrack(loop: LoopLine): Track {
  const frame = (x: number, z: number, nx: number, nz: number): PathFrame => {
    const l = Math.hypot(nx, nz) || 1;
    return { x, z, nx, nz, tx: nz / l, tz: -nx / l };
  };
  return {
    id: loop.id,
    height: loop.height,
    from: 0,
    to: loop.length,
    half: LOOP_HALF_WIDTH,
    tracks: [0],
    closed: true,
    stations: loop.stations,
    pillars: loop.pillars,
    column: 0.1,
    platform: [0.04, 0.13],
    at: (s) => {
      const f = loopFrame(loop, s);
      return frame(f.x, f.z, -Math.sin(f.angle), Math.cos(f.angle));
    },
    path: (a, b) => loopSamples(loop, a, b).map((p) => frame(p.x, p.z, p.nx, p.nz)),
  };
}

function* steps(from: number, to: number, pitch: number): Generator<number> {
  const n = Math.max(1, Math.round((to - from) / pitch));
  for (let i = 0; i < n; i += 1) yield from + ((i + 0.5) * (to - from)) / n;
}

/** Builds one elevated line. `k`: scale of widths and heights. */
function elevated(b: SolidBuilder, tr: Track, k: number, rail: RailSpec): void {
  const h = tr.height;
  const H = tr.half;
  /** Point across the line at `off`, height `y` above the ground (transit units), at a frame moved `along` it (plate units). */
  const p = (f: PathFrame, off: number, y: number, along = 0): P3 => [f.x + f.nx * off * k + f.tx * along, y * k, f.z + f.nz * off * k + f.tz * along];
  const run = (s0: number, s1: number, section: ReadonlyArray<readonly [number, number]>, f: Finish): void =>
    b.sweep(tr.path(s0, s1), section.map(([o, y]) => [o * k, y * k] as const), f, !tr.closed || s1 - s0 < tr.to - tr.from);
  const whole = (section: ReadonlyArray<readonly [number, number]>, f: Finish): void => run(tr.from, tr.to, section, f);

  // the deck: a slab with thin edges, thicker over the girders, and a kerb on each side
  const under = h - DECK;
  whole([[-H, h], [-H, h - 0.007], [-H + 0.02, under], [H - 0.02, under], [H, h - 0.007], [H, h]], CONCRETE);
  for (const side of [-1, 1]) {
    whole(rect(side * (H - 0.009), side * H, h - 0.001, h + 0.0125), CONCRETE_PALE);
    whole(rect(side * (H + 0.0005), side * (H + 0.003), h - 0.0065, h - 0.003), CONCRETE_DARK); // the drip under the edge
    const gap = (s: number): boolean => tr.stations.some((c) => Math.abs(c - s) < (STATION_LENGTH * k) / 2);
    const rung = 0.0009 * k;
    let from = tr.from;
    const stops = [...tr.stations.map((c) => [c - (STATION_LENGTH * k) / 2, c + (STATION_LENGTH * k) / 2] as const), [tr.to, tr.to] as const];
    for (const [a, z] of stops) {
      if (a - from > 0.02) {
        const path = tr.path(from, a);
        for (const y of [0.021, 0.029]) b.pipe(path.map((f) => p(f, side * (H - 0.0045), h + y)), rung, GALVANISED, 5); // the handrail
      }
      from = Math.max(from, z);
    }
    for (const s of steps(tr.from, tr.to, 0.06)) if (!gap(s)) b.beam(p(tr.at(s), side * (H - 0.0045), h + 0.012), p(tr.at(s), side * (H - 0.0045), h + 0.0295), 0.0016 * k, 0.0016 * k, GALVANISED);
  }
  if (tr.tracks.length > 1) whole(rect(-0.008, 0.008, h - 0.001, h + 0.0045), CONCRETE_PALE); // the cable trough between the tracks

  const g = rail.gauge;
  for (const c of tr.tracks) {
    const bed = g + 0.012;
    whole([[c - bed - 0.004, h - 0.001], [c + bed + 0.004, h - 0.001], [c + bed, h + BALLAST_TOP], [c - bed, h + BALLAST_TOP]], BALLAST);
    for (const side of [-1, 1]) {
      const r = c + side * g;
      const y = h + BALLAST_TOP + 0.001;
      // foot, web and head of a rail, the head polished by the wheels
      whole([[r - 0.0019, y], [r + 0.0019, y], [r + 0.0004, y + 0.0011], [r + 0.0004, h + RAIL_TOP - 0.0013], [r - 0.0004, h + RAIL_TOP - 0.0013], [r - 0.0004, y + 0.0011]], RAIL_SIDE);
      whole([[r - 0.0011, h + RAIL_TOP - 0.0014], [r + 0.0011, h + RAIL_TOP - 0.0014], [r + 0.0011, h + RAIL_TOP - 0.0003], [r + 0.0007, h + RAIL_TOP], [r - 0.0007, h + RAIL_TOP], [r - 0.0011, h + RAIL_TOP - 0.0003]], RAIL_HEAD);
    }
    const out = c === 0 ? 1 : Math.sign(c);
    const live = c + out * 0.0352;
    whole(rect(live - 0.0009, live + 0.0009, h + RAIL_TOP + 0.0018, h + RAIL_TOP + 0.0042), RAIL_SIDE);
    whole(rect(live - 0.0018, live + 0.0024, h + RAIL_TOP + 0.0088, h + RAIL_TOP + 0.0096), LIVE_COVER);
    for (const s of steps(tr.from, tr.to, rail.tieSpacing * 5)) b.beam(p(tr.at(s), live + out * 0.0012, h + 0.001), p(tr.at(s), live + out * 0.0012, h + RAIL_TOP + 0.0088), 0.0024 * k, 0.0024 * k, CONCRETE_PALE); // insulators
  }

  // plate girders under the deck: web, flanges, stiffeners, cross bracing
  const offs = tr.tracks.length > 1 ? [-0.108, -0.036, 0.036, 0.108] : [-0.036, 0.036];
  const low = under - GIRDER_DEPTH;
  for (const o of offs) {
    whole(rect(o - 0.0008, o + 0.0008, low, under), GIRDER);
    whole(rect(o - 0.0075, o + 0.0075, low - 0.0012, low + 0.0006), GIRDER);
    whole(rect(o - 0.0065, o + 0.0065, under - 0.0014, under), GIRDER);
  }
  for (const s of steps(tr.from, tr.to, 0.11)) {
    const f = tr.at(s);
    for (const o of offs) b.beam(p(f, o - 0.006, low + GIRDER_DEPTH / 2), p(f, o + 0.006, low + GIRDER_DEPTH / 2), 0.001 * k, (GIRDER_DEPTH - 0.002) * k, GIRDER);
  }
  for (const s of steps(tr.from, tr.to, 0.22)) {
    const f = tr.at(s);
    for (let i = 1; i < offs.length; i += 1) {
      b.beam(p(f, offs[i - 1]!, low + 0.003), p(f, offs[i]!, under - 0.004), 0.0022 * k, 0.0022 * k, GIRDER);
      b.beam(p(f, offs[i - 1]!, under - 0.004), p(f, offs[i]!, low + 0.003), 0.0022 * k, 0.0022 * k, GIRDER);
    }
  }

  // piers: two round columns on plinths, a cap beam that thins towards its ends, bearings, a rain pipe
  const pier = (s: number, column: number, reach: number): void => {
    const f = tr.at(s);
    const cap = low - 0.0012;
    const along = [-0.024 * k, 0.024 * k].map((d) => ({ ...f, x: f.x + f.tx * d, z: f.z + f.tz * d }));
    b.sweep(along, ([[-reach, cap], [-reach, cap - 0.009], [-reach + 0.035, cap - CAP], [reach - 0.035, cap - CAP], [reach, cap - 0.009], [reach, cap]] as const).map(([o, y]) => [o * k, y * k] as const), CONCRETE_PALE, true);
    for (const side of [-1, 1]) {
      const foot = (y: number): P3 => p(f, side * column, y);
      b.pipe([foot(0.016), foot(cap - CAP * 0.55)], 0.0165 * k, CONCRETE, 20);
      b.pipe([foot(cap - CAP - 0.012), foot(cap - CAP * 0.6)], [0.0165 * k, 0.0215 * k], CONCRETE, 20);
      b.pipe([foot(-0.01), foot(0.014), foot(0.019)], [0.027 * k, 0.027 * k, 0.018 * k], CONCRETE_DARK, 20);
      for (const y of [0.03, 0.034]) b.pipe([foot(y), foot(y + 0.0016)], 0.0171 * k, y < 0.032 ? TACTILE : DARK_STEEL, 20); // the height marks a driver sees
    }
    b.pipe([p(f, column + 0.0185, 0.01), p(f, column + 0.0185, cap - CAP * 0.7), p(f, column + 0.0185, cap)], 0.0022 * k, GALVANISED, 7);
    for (const o of offs) if (Math.abs(o) < reach) b.beam(p(f, o, cap + 0.0002, -0.008 * k), p(f, o, cap + 0.0002, 0.008 * k), 0.013 * k, 0.0026 * k, RUBBER);
  };
  for (const s of tr.pillars) pier(s, tr.column, tr.column + 0.028);

  for (const s of tr.stations) station(b, tr, s, k, p, run, pier);
}

type At = (f: PathFrame, off: number, y: number, along?: number) => P3;

/** Side platforms at the floor of the cars, under a vault of steel ribs with glass on top and panels of the line's colour at its feet. */
function station(b: SolidBuilder, tr: Track, s: number, k: number, p: At, run: (a: number, z: number, section: ReadonlyArray<readonly [number, number]>, f: Finish) => void, pier: (s: number, column: number, reach: number) => void): void {
  const half = (STATION_LENGTH * k) / 2;
  const h = tr.height;
  const [P0, P1] = tr.platform;
  const top = h + PLATFORM_TOP;
  const paint: Finish = { color: LINE_COLOR[tr.id], matter: 'paint' };
  for (const e of [-1, 0, 1]) pier(s + e * (half - 0.06 * k), Math.min(tr.column, P1 - 0.03), P1);
  const spring = h + 0.112;
  const rise = 0.088;
  const N = 16;
  const arc = (i: number, grow = 0): readonly [number, number] => {
    const a = (i / N) * Math.PI;
    return [-(P1 + grow) * Math.cos(a) * 0.995, spring + (rise + grow) * Math.sin(a)];
  };
  for (const side of [-1, 1]) {
    run(s - half, s + half, rect(side * P0, side * P1, h - DECK, top - 0.0045), CONCRETE_DARK);
    run(s - half, s + half, rect(side * (P0 - 0.0022), side * (P0 + 0.006), top - 0.0045, top), EDGE);
    run(s - half, s + half, rect(side * (P0 + 0.006), side * P1, top - 0.0045, top - 0.001), CONCRETE_DARK);
    // paving slabs with open joints, the warning strip along the edge
    const rows = 4;
    const pitch = 0.028;
    const w = (P1 - 0.004 - (P0 + 0.0165)) / rows;
    let n = 0;
    for (const u of steps(s - half, s + half, pitch * k)) {
      const f = tr.at(u);
      for (let r = 0; r < rows; r += 1) {
        const o = side * (P0 + 0.0165 + (r + 0.5) * w);
        b.beam(p(f, o, top - 0.0008, -(pitch / 2 - 0.0005) * k), p(f, o, top - 0.0008, (pitch / 2 - 0.0005) * k), (w - 0.0009) * k, 0.0017 * k, PAVING[(n * 7 + r * 5) % 3]!);
      }
      b.beam(p(f, side * (P0 + 0.0112), top - 0.0006, -(pitch / 2 - 0.0003) * k), p(f, side * (P0 + 0.0112), top - 0.0006, (pitch / 2 - 0.0003) * k), 0.0088 * k, 0.0022 * k, TACTILE);
      n += 1;
    }
    // the back of the platform: posts, panes, a rail; benches, adverts and name boards between
    for (const u of steps(s - half, s + half, 0.1 * k)) {
      const f = tr.at(u);
      b.beam(p(f, side * (P1 - 0.003), top), p(f, side * (P1 - 0.003), spring), 0.0024 * k, 0.0036 * k, DARK_STEEL);
      b.beam(p(f, side * (P1 - 0.003), top + 0.022, 0.0035 * k), p(f, side * (P1 - 0.003), top + 0.022, 0.0965 * k), 0.0006 * k, 0.03 * k, PANE);
    }
    run(s - half, s + half, rect(side * (P1 - 0.005), side * (P1 - 0.001), top + 0.038, top + 0.0405), GALVANISED);
    run(s - half, s + half, rect(side * (P1 - 0.006), side * (P1 + 0.001), spring - 0.002, spring + 0.003), DARK_STEEL);
    for (const c of [-0.3, 0.3]) {
      const f = tr.at(s + c * k);
      const o = side * (P1 - 0.018);
      for (let j = 0; j < 4; j += 1) b.beam(p(f, o + (j - 1.5) * 0.0036, top + 0.0112, -0.045 * k), p(f, o + (j - 1.5) * 0.0036, top + 0.0112, 0.045 * k), 0.003 * k, 0.0011 * k, WOOD);
      for (let j = 0; j < 3; j += 1) b.beam(p(f, o + side * (0.0082 + j * 0.0008), top + 0.0155 + j * 0.0034, -0.045 * k), p(f, o + side * (0.0082 + j * 0.0008), top + 0.0155 + j * 0.0034, 0.045 * k), 0.001 * k, 0.0028 * k, WOOD);
      for (const e of [-0.036, 0.036]) {
        b.beam(p(f, o - 0.006, top + 0.0095, e * k), p(f, o + 0.006, top + 0.0095, e * k), 0.0018 * k, 0.0018 * k, DARK_STEEL);
        for (const q of [-0.005, 0.005]) b.beam(p(f, o + q, top, e * k), p(f, o + q, top + 0.0095, e * k), 0.0016 * k, 0.0016 * k, DARK_STEEL);
      }
    }
    const f = tr.at(s);
    // the name of the station, white on the colour of the line, and the clock face of the next train
    b.beam(p(f, side * (P1 - 0.0065), top + 0.052, -0.09 * k), p(f, side * (P1 - 0.0065), top + 0.052, 0.09 * k), 0.0016 * k, 0.013 * k, WHITE);
    b.beam(p(f, side * (P1 - 0.0077), top + 0.052, -0.088 * k), p(f, side * (P1 - 0.0077), top + 0.052, 0.088 * k), 0.0012 * k, 0.0105 * k, paint);
    for (const c of [-0.18, 0.18]) {
      const g = tr.at(s + c * k);
      const o = side * (P0 + 0.035);
      b.beam(p(g, o - 0.017, top + 0.055), p(g, o + 0.017, top + 0.055), 0.005 * k, 0.011 * k, SIGN);
      for (const e of [-1, 1]) for (const line of [0, 1]) b.beam(p(g, o - 0.0145, top + 0.0575 - line * 0.0045, e * 0.0026 * k), p(g, o + (line ? 0.004 : 0.0135), top + 0.0575 - line * 0.0045, e * 0.0026 * k), 0.0004 * k, 0.0021 * k, AMBER);
      for (const e of [-0.012, 0.012]) b.pipe([p(g, o + e, top + 0.0605), p(g, o + e, spring + 0.045)], 0.0006 * k, GALVANISED, 5);
    }
    // the gate at the end of the platform
    for (const e of [-1, 1]) {
      const g = tr.at(s + e * (half - 0.004));
      for (const y of [0.012, 0.026]) b.beam(p(g, side * (P0 + 0.012), top + y), p(g, side * P1, top + y), 0.0014 * k, 0.0014 * k, GALVANISED);
      for (let j = 0; j < 7; j += 1) b.beam(p(g, side * (P0 + 0.012 + (j / 6) * (P1 - P0 - 0.013)), top), p(g, side * (P0 + 0.012 + (j / 6) * (P1 - P0 - 0.013)), top + 0.0265), 0.001 * k, 0.001 * k, GALVANISED);
    }
    run(s - half + 0.02, s + half - 0.02, rect(side * (P1 - 0.052), side * (P1 - 0.047), spring + 0.036, spring + 0.0385), TUBE_LIGHT); // light tubes under the vault
    run(s - half + 0.02, s + half - 0.02, rect(side * (P1 - 0.0535), side * (P1 - 0.0455), spring + 0.0385, spring + 0.041), DARK_STEEL);
  }
  // the vault
  const shell = tr.path(s - half - 0.01 * k, s + half + 0.01 * k);
  for (let i = 0; i < N; i += 1) {
    const glazed = i >= 4 && i < N - 4;
    const [a, c] = [arc(i), arc(i + 1)];
    const [d, e] = [arc(i + 1, 0.0014), arc(i, 0.0014)];
    b.sweep(shell, [a, c, d, e].map(([o, y]) => [o * k, y * k] as const), glazed ? PANE : paint, true);
    if (i % 4 === 0 || i === N / 2) run(s - half - 0.01 * k, s + half + 0.01 * k, [[a[0] - 0.0012, a[1] - 0.004], [a[0] + 0.0012, a[1] - 0.004], [a[0] + 0.0012, a[1] + 0.002], [a[0] - 0.0012, a[1] + 0.002]], DARK_STEEL); // purlins
  }
  for (const u of steps(s - half - 0.01, s + half + 0.01, 0.11 * k)) {
    const f = tr.at(u);
    for (let i = 0; i < N; i += 1) {
      const [a, c] = [arc(i, -0.003), arc(i + 1, -0.003)];
      b.beam(p(f, a[0], a[1]), p(f, c[0], c[1]), 0.0028 * k, 0.0058 * k, DARK_STEEL, [f.tx, 0, f.tz]);
    }
    b.pipe([p(f, arc(2)[0], arc(2)[1] - 0.003), p(f, arc(N - 2)[0], arc(N - 2)[1] - 0.003)], 0.0007 * k, GALVANISED, 5); // the tie rod
  }
}

/** The cable car: towers, sheaves, both ropes and the two terminals. */
function cableway(b: SolidBuilder, car: CableCar, k: number): void {
  const n = car.pylons.length;
  const r = (v: number): number => v * k;
  car.pylons.forEach(([x, z], i) => {
    const [nx, nz] = cableTurn(car, i);
    const tx = nz;
    const tz = -nx;
    const at = (along: number, across: number, y: number): P3 => [x + tx * along + nx * across, y, z + tz * along + nz * across];
    const end = i === 0 || i === n - 1;
    const H = ropeTop(car, i);
    const foot = car.feet?.[i] ?? 0;
    const under = car.feet ? 0.25 * k : 0; // on a slope the footings go down into the rock
    const top = H + r(0.03);
    const wide = (f: number): number => r(0.052 - 0.036 * f);
    const corner = (c: readonly [number, number], f: number): P3 => at(c[0] * wide(f), c[1] * wide(f), foot + (top - foot) * f);
    const corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const;
    for (const c of corners) {
      b.beam(corner(c, 0), corner(c, 1), r(0.0072), r(0.0072), PYLON, [nx, 0, nz]);
      b.beam(at(c[0] * wide(0), c[1] * wide(0), foot - 0.02 - under), at(c[0] * wide(0), c[1] * wide(0), foot + r(0.018)), r(0.03), r(0.03), CONCRETE);
      b.beam(at(c[0] * wide(0), c[1] * wide(0), foot + r(0.018)), at(c[0] * wide(0), c[1] * wide(0), foot + r(0.021)), r(0.018), r(0.018), DARK_STEEL);
    }
    const levels = [0, 0.13, 0.26, 0.38, 0.49, 0.59, 0.68, 0.76, 0.83, 0.89, 0.945, 1];
    for (let l = 0; l < levels.length; l += 1) {
      for (let c = 0; c < 4; c += 1) {
        const a = corners[c]!;
        const e = corners[(c + 1) % 4]!;
        if (l > 0) b.beam(corner(a, levels[l]!), corner(e, levels[l]!), r(0.0036), r(0.0036), PYLON);
        if (l + 1 < levels.length) {
          b.beam(corner(a, levels[l]!), corner(e, levels[l + 1]!), r(0.003), r(0.003), PYLON);
          b.beam(corner(e, levels[l]!), corner(a, levels[l + 1]!), r(0.003), r(0.003), PYLON);
        }
      }
    }
    // the ladder up one face, with its hoops
    for (const e of [-0.0045, 0.0045]) b.beam(at(r(e), wide(0) + r(0.004), foot + r(0.02)), at(r(e), wide(1) + r(0.004), top), r(0.0009), r(0.0009), GALVANISED);
    for (let y = r(0.03); y < top - foot; y += r(0.014)) b.beam(at(-r(0.0045), wide(y / (top - foot)) + r(0.004), foot + y), at(r(0.0045), wide(y / (top - foot)) + r(0.004), foot + y), r(0.0008), r(0.0008), GALVANISED);
    // the cross arm: two chords and their web, painted for aircraft at the ends, a catwalk along each sheave train
    const arm = car.side + r(0.012);
    for (const e of [-1, 1]) {
      b.beam(at(e * r(0.012), -arm, H + r(0.03)), at(e * r(0.012), arm, H + r(0.03)), r(0.005), r(0.005), PYLON);
      b.beam(at(e * r(0.012), -arm * 0.5, H - r(0.004)), at(e * r(0.012), arm * 0.5, H - r(0.004)), r(0.004), r(0.004), PYLON);
      for (const q of [-1, 1]) {
        b.beam(at(e * r(0.012), q * arm * 0.5, H - r(0.004)), at(e * r(0.012), q * arm, H + r(0.03)), r(0.004), r(0.004), PYLON);
        for (let j = 0; j < 5; j += 1) b.beam(at(e * r(0.012), (q * arm * j) / 5, H + r(0.03)), at(e * r(0.012), (q * arm * (j + 0.5)) / 5, H + (j < 2 ? -r(0.004) : r(0.012))), r(0.0022), r(0.0022), PYLON);
      }
    }
    for (const q of [-1, 1]) {
      for (let j = 0; j < 4; j += 1) b.pipe([at(0, q * (arm - r(0.002 + j * 0.004)), H + r(0.033)), at(0, q * (arm - r(0.006 + j * 0.004)), H + r(0.033))], r(0.0055), j % 2 ? WHITE : RED, 10);
      const o = q * car.side;
      for (const e of [-1, 1]) b.beam(at(e * r(0.012), o + q * r(0.013), H + r(0.03)), at(e * r(0.012), o + q * r(0.013), H - r(0.008)), r(0.004), r(0.004), PYLON);
      b.beam(at(-r(0.062), o + q * r(0.013), H - r(0.007)), at(r(0.062), o + q * r(0.013), H - r(0.007)), r(0.0045), r(0.008), DARK_STEEL);
      for (let j = 0; j < 6; j += 1) {
        const s = r((j - 2.5) * 0.0225);
        const wheel: P3 = at(s, o, H - r(0.0085));
        const axis = (d: number): P3 => [wheel[0] + nx * d, wheel[1], wheel[2] + nz * d];
        b.pipe([axis(-r(0.0034)), axis(-r(0.0014)), axis(r(0.0014)), axis(r(0.0034))], [r(0.0082), r(0.0072), r(0.0072), r(0.0082)], RUBBER, 18);
        b.pipe([axis(-r(0.0042)), axis(q * r(0.012))], r(0.0022), GALVANISED, 8);
      }
      b.beam(at(-r(0.066), o + q * r(0.024), H - r(0.012)), at(r(0.066), o + q * r(0.024), H - r(0.012)), r(0.013), r(0.001), GALVANISED);
      for (const y of [0.0, 0.012]) b.beam(at(-r(0.066), o + q * r(0.031), H + r(y)), at(r(0.066), o + q * r(0.031), H + r(y)), r(0.0009), r(0.0009), GALVANISED);
      for (let j = 0; j < 5; j += 1) b.beam(at(r((j - 2) * 0.033), o + q * r(0.031), H - r(0.012)), at(r((j - 2) * 0.033), o + q * r(0.031), H + r(0.012)), r(0.0009), r(0.0009), GALVANISED);
    }
    b.pipe([at(0, 0, top), at(0, 0, top + r(0.035))], r(0.0014), GALVANISED, 7);
    b.pipe([at(0, 0, top + r(0.035)), at(0, 0, top + r(0.041))], r(0.0034), finish('#ff3a24', 'lamp'), 10); // the aviation lamp
    if (end) terminal(b, at, i === 0 ? -1 : 1, car, k, H, foot - under);
  });
  for (const side of [-1, 1] as const) {
    for (let i = 1; i < n; i += 1) {
      const pts: P3[] = [];
      for (let j = 0; j <= 28; j += 1) {
        const q = cablePoint(car, car.arc[i - 1]! + ((car.arc[i]! - car.arc[i - 1]!) * (j === 28 ? 0.999999 : j)) / 28, side);
        pts.push([q.x, q.y, q.z]);
      }
      b.pipe(pts, r(0.0017), ROPE, 7);
    }
  }
}

/** A terminal round the last tower: a deck at the level of the cabins, railings, a lift shaft from the street, a roof over the bull wheel. */
function terminal(b: SolidBuilder, at: (along: number, across: number, y: number) => P3, way: -1 | 1, car: CableCar, k: number, H: number, foot: number): void {
  const r = (v: number): number => v * k;
  const floor = H - r(0.158); // just under the cabins, 3.05 m below the rope
  const wide = car.side + r(0.095);
  const [a0, a1] = [-r(0.1) * way, r(0.27) * way];
  b.beam(at(a0, 0, floor - r(0.006)), at(a1, 0, floor - r(0.006)), wide * 2, r(0.012), CONCRETE_PALE);
  b.beam(at(a0, 0, floor + r(0.0006)), at(a1, 0, floor + r(0.0006)), wide * 2 - r(0.01), r(0.0014), PAVING[1]);
  for (const q of [-1, 1]) {
    b.beam(at(a0, q * wide * 0.55, floor - r(0.02)), at(a1, q * wide * 0.55, floor - r(0.02)), r(0.008), r(0.018), GIRDER);
    b.beam(at(a0, q * (car.side - r(0.052)), floor + r(0.0015)), at(a1 * 0.62, q * (car.side - r(0.052)), floor + r(0.0015)), r(0.006), r(0.001), TACTILE);
    for (const y of [0.015, 0.03]) b.beam(at(a0, q * (wide - r(0.004)), floor + r(y)), at(a1, q * (wide - r(0.004)), floor + r(y)), r(0.0016), r(0.0016), GALVANISED);
    b.beam(at(a0, q * (wide - r(0.004)), floor + r(0.0155)), at(a1, q * (wide - r(0.004)), floor + r(0.0155)), r(0.0006), r(0.024), PANE);
    for (let j = 0; j <= 9; j += 1) b.beam(at(a0 + ((a1 - a0) * j) / 9, q * (wide - r(0.004)), floor), at(a0 + ((a1 - a0) * j) / 9, q * (wide - r(0.004)), floor + r(0.031)), r(0.0017), r(0.0017), GALVANISED);
    for (const f of [0.03, 0.5, 0.97]) b.beam(at(a0 + (a1 - a0) * f, q * (wide - r(0.012)), floor), at(a0 + (a1 - a0) * f, q * (wide - r(0.012)), H + r(0.075)), r(0.007), r(0.007), DARK_STEEL);
    // braces from the shaft under the deck
    b.beam(at(way * r(0.2), q * r(0.045), floor - r(0.14)), at(way * r(0.03), q * wide * 0.55, floor - r(0.026)), r(0.009), r(0.009), GIRDER);
  }
  // the roof: a gentle barrel of standing-seam sheet, open at both ends
  const roof = (i: number, up = 0): readonly [number, number] => {
    const a = ((i / 12) * 2 - 1) * 1;
    return [a * (wide + r(0.02)), H + r(0.078 + up) + r(0.05) * (1 - a * a)];
  };
  const paint: Finish = finish('#a63a2c', 'paint');
  for (let i = 0; i < 12; i += 1) {
    const [q0, y0] = roof(i);
    const [q1, y1] = roof(i + 1);
    const e = r(0.03) * way;
    b.beam(at(a0 - e, (q0 + q1) / 2, (y0 + y1) / 2), at(a1 + e, (q0 + q1) / 2, (y0 + y1) / 2), Math.hypot(q1 - q0, y1 - y0) * 1.01, r(0.003), paint, normalUp(at, q1 - q0, y1 - y0));
    b.beam(at(a0 - e, q0, y0 + r(0.002)), at(a1 + e, q0, y0 + r(0.002)), r(0.0016), r(0.005), paint);
  }
  for (const f of [0.03, 0.5, 0.97]) for (let i = 0; i < 12; i += 1) b.beam(at(a0 + (a1 - a0) * f, ...roof(i, -0.005)), at(a0 + (a1 - a0) * f, ...roof(i + 1, -0.005)), r(0.005), r(0.007), DARK_STEEL);
  for (const q of [-0.5, 0.5]) b.beam(at(a0, q * wide, H + r(0.1)), at(a1, q * wide, H + r(0.1)), r(0.005), r(0.003), TUBE_LIGHT);
  // the bull wheel that turns the rope round, on its shaft, with the rope over its rim
  const hub = way * r(0.13);
  const ring = (rad: number, y: number): P3[] => Array.from({ length: 41 }, (_, j) => at(hub + Math.cos((j / 40) * Math.PI * 2) * rad, Math.sin((j / 40) * Math.PI * 2) * rad, y));
  b.pipe(ring(car.side - r(0.004), H), r(0.0045), GALVANISED, 8);
  b.pipe(ring(car.side - r(0.016), H), r(0.0035), finish('#c8a63a', 'paint'), 8);
  for (let j = 0; j < 8; j += 1) {
    const a = (j / 8) * Math.PI * 2;
    b.beam(at(hub, 0, H), at(hub + Math.cos(a) * (car.side - r(0.008)), Math.sin(a) * (car.side - r(0.008)), H), r(0.006), r(0.004), finish('#c8a63a', 'paint'));
  }
  b.pipe([at(hub, 0, H - r(0.012)), at(hub, 0, H + r(0.09))], r(0.011), DARK_STEEL, 16);
  b.pipe(Array.from({ length: 21 }, (_, j) => { const a = ((j / 20) * 2 - 1) * (Math.PI / 2); return at(hub + way * Math.cos(a) * car.side, Math.sin(a) * car.side, H); }), r(0.0017), ROPE, 7);
  for (const q of [-1, 1]) b.pipe([at(0, q * car.side, H), at(hub, q * car.side, H)], r(0.0017), ROPE, 7);
  // the lift from the street: a steel frame with glass between, a door at the foot
  const cx = way * r(0.2);
  const s = r(0.045);
  const h = floor - r(0.01) - foot;
  for (const e of [-1, 1]) for (const q of [-1, 1]) b.beam(at(cx + e * s, q * s, foot), at(cx + e * s, q * s, floor + r(0.09)), r(0.008), r(0.008), DARK_STEEL);
  const floors = Math.max(3, Math.round(h / r(0.12)));
  for (let j = 0; j <= floors; j += 1) {
    const y = foot + r(0.01) + ((h - r(0.01)) * j) / floors;
    for (const e of [-1, 1]) {
      b.beam(at(cx - s, e * s, y), at(cx + s, e * s, y), r(0.005), r(0.006), DARK_STEEL);
      b.beam(at(cx + e * s, -s, y), at(cx + e * s, s, y), r(0.005), r(0.006), DARK_STEEL);
      if (j < floors) {
        const [y0, y1] = [y + r(0.003), y + (h - r(0.01)) / floors - r(0.003)];
        b.face([at(cx - s, e * s, y0), at(cx + s, e * s, y0), at(cx + s, e * s, y1), at(cx - s, e * s, y1)], subtract(at(cx, e * s, y0), at(cx, 0, y0)), PANE);
        b.face([at(cx + e * s, -s, y0), at(cx + e * s, s, y0), at(cx + e * s, s, y1), at(cx + e * s, -s, y1)], subtract(at(cx + e * s, 0, y0), at(cx, 0, y0)), PANE);
      }
    }
  }
  b.beam(at(cx, 0, foot + r(0.02)), at(cx, 0, foot + h), r(0.05), r(0.05), CONCRETE_DARK);
  b.beam(at(cx, 0, floor + r(0.09)), at(cx, 0, floor + r(0.098)), s * 2.4, s * 2.4, DARK_STEEL);
  b.beam(at(cx + way * r(0.046), 0, foot), at(cx + way * r(0.046), 0, foot + r(0.05)), r(0.045), r(0.004), GALVANISED);
}

const subtract = (a: P3, b: P3): P3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
/** The direction up from a roof strip that climbs `dy` over `dq` across. */
function normalUp(at: (along: number, across: number, y: number) => P3, dq: number, dy: number): P3 {
  const o = at(0, 0, 0);
  return subtract(at(0, -dy, dq), o);
}

/** One sleeper with the clips of both rails, along x, its origin on the ballast (transit units): the view repeats it under every track. */
export function buildSleeperGeometry(rail: RailSpec): BufferGeometry {
  const b = new SolidBuilder();
  const g = rail.gauge;
  b.beam([0, -0.0004, -g - 0.0095], [0, -0.0004, g + 0.0095], 0.0062, 0.0034, SLEEPER);
  for (const side of [-1, 1]) for (const e of [-1, 1]) b.beam([0, 0.0018, side * g + e * 0.0011], [0, 0.0016, side * g + e * 0.0032], 0.0026, 0.0011, CLIP);
  return b.geometry();
}

/** Where the sleepers of a line or a loop lie: on the ballast of each track, turned with it. */
export function sleeperPlaces(line: RailLine | LoopLine, rail: RailSpec, k: number): Array<{ x: number; y: number; z: number; yaw: number }> {
  const tr = 'axis' in line ? lineTrack(line) : loopTrack(line);
  const out: Array<{ x: number; y: number; z: number; yaw: number }> = [];
  for (const s of steps(tr.from, tr.to, rail.tieSpacing)) {
    const f = tr.at(s);
    for (const c of tr.tracks) out.push({ x: f.x + f.nx * c * k, y: (tr.height + BALLAST_TOP) * k, z: f.z + f.nz * c * k, yaw: -Math.atan2(f.tz, f.tx) });
  }
  return out;
}

/** The metro viaducts and stations, and the towers, ropes and terminals of the cable car: one static geometry with its matters. */
export function buildTransitGeometry(lines: readonly RailLine[], car: CableCar | null, scale = 1, rail: RailSpec = DEFAULT_RAIL, loops: readonly LoopLine[] = []): BufferGeometry {
  const b = new SolidBuilder();
  for (const loop of loops) elevated(b, loopTrack(loop), scale, rail);
  for (const line of lines) elevated(b, lineTrack(line), scale, rail);
  if (car) cableway(b, car, scale);
  return b.geometry();
}
