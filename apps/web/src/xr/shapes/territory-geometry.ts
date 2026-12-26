/**
 * The edge of a town world: no cut disc. A ring of mountains (rock, or sand dunes in a warm palette) with a few pines on
 * their slopes closes the territory, and the main streets do not stop at it: they run on through passes to the horizon,
 * with a bridge over a river, road posts, direction plaques and a "safe travels" sign at the gate. Pure geometry in plate
 * metres, one merged BufferGeometry with vertex colors (flat shaded by baked light), built from the same `City` the
 * placement uses so every road leaves the grid exactly where a street does.
 */
import { BufferGeometry, Color, Float32BufferAttribute } from 'three';
import { type City } from '@/engine/city';
import { hashSeed, mulberry32 } from '@/engine/prng';

export interface TerritoryLook {
  readonly terrain: string;
  readonly background: string;
}

/** A sign to hang on a post: its text and where it faces (a unit vector on the ground). */
export interface TerritorySign {
  readonly text: 'SAFE TRAVELS' | 'WELCOME';
  readonly x: number;
  readonly z: number;
  readonly y: number;
  readonly nx: number;
  readonly nz: number;
}

export interface ForestTree {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** Height in plate metres. */
  readonly tall: number;
  /** How much of the haze of its row lies over it, 0 to 1. */
  readonly haze: number;
  /** 0 to 1, to choose its species and its turn. */
  readonly pick: number;
}

export interface Territory {
  readonly geometry: BufferGeometry;
  readonly water: BufferGeometry;
  /** The mountains, smooth and lit by the scene. */
  readonly mountains: BufferGeometry;
  /** Where the trees of their slopes stand. */
  readonly forest: readonly ForestTree[];
  readonly signs: readonly TerritorySign[];
  /** Radius where the mountains end, plate metres. */
  readonly outer: number;
}

/** A road that leaves the grid: along `axis` at `at`, outward in the direction `dir`, from `start` to `end`. */
interface Exit {
  readonly axis: 'x' | 'z';
  readonly at: number;
  readonly dir: 1 | -1;
  readonly start: number;
  readonly end: number;
}

const LIGHT = [-0.45, 0.8, 0.35] as const;
const ASPHALT = new Color('#43454e');
const DASH = new Color('#e8e4d0');
const CONCRETE = new Color('#b4b6bd');
const CONCRETE_DARK = new Color('#6c6f78');
const POST = new Color('#eceae0');
const BOARD = new Color('#1f7a4d');
const BOARD_EDGE = new Color('#e8f2e8');
const RIVER = new Color('#2f87b8');
const Y_ROAD = 0.009;
const Y_MARK = 0.0115;
const Y_WATER = 0.007;
const DECK_Y = 0.05;

/** Is this palette warm and dry (sand, dunes) rather than green or cold (rock)? */
export function isDesertLook(terrain: string): boolean {
  const hsl = { h: 0, s: 0, l: 0 };
  new Color(terrain).getHSL(hsl);
  return hsl.s > 0.18 && hsl.h >= 0.05 && hsl.h <= 0.17;
}

/** The central street and one more of each axis leave the town, both ways; with a river ring only the central ones, the streets that cross it by a bridge. */
export function exitsOf(city: City): Exit[] {
  const half = city.half;
  const exits: Exit[] = [];
  for (const axis of ['x', 'z'] as const) {
    const lines = city.streets.filter((s) => s.axis === axis).map((s) => s.at);
    if (lines.length === 0) continue;
    const near = (target: number): number => lines.reduce((best, at) => (Math.abs(at - target) < Math.abs(best - target) ? at : best), lines[0]!);
    const picks = city.river ? [near(0)] : [...new Set([near(0), near(half * 0.5)])];
    for (const at of picks) {
      const plate = Math.sqrt(Math.max(0, half * half - at * at)) - 0.2;
      const start = city.river ? Math.max(plate, city.river.radius + city.river.halfWidth - 0.1) : plate; // beyond the river, where the bridge lands
      for (const dir of [1, -1] as const) exits.push({ axis, at, dir, start, end: half * 3.2 });
    }
  }
  return exits;
}

function pointOn(e: Exit, u: number): [number, number] {
  return e.axis === 'x' ? [e.dir * u, e.at] : [e.at, e.dir * u];
}

/** Distance from a ground point to the road of an exit (from its start outward). */
function roadDistance(e: Exit, x: number, z: number): number {
  const along = e.axis === 'x' ? x * e.dir : z * e.dir;
  const across = e.axis === 'x' ? z - e.at : x - e.at;
  return along < e.start ? Math.hypot(along - e.start, across) : Math.abs(across);
}

class Soup {
  readonly positions: number[] = [];
  readonly colors: number[] = [];
  private readonly scratch = new Color();

  /** One flat triangle, shaded by its normal against the baked light. */
  tri(a: readonly number[], b: readonly number[], c: readonly number[], color: Color, shade = true): void {
    let k = 1;
    if (shade) {
      const ux = b[0]! - a[0]!, uy = b[1]! - a[1]!, uz = b[2]! - a[2]!;
      const vx = c[0]! - a[0]!, vy = c[1]! - a[1]!, vz = c[2]! - a[2]!;
      let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
      const len = Math.hypot(nx, ny, nz) || 1;
      nx /= len; ny /= len; nz /= len;
      const d = Math.abs(nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]);
      k = 0.62 + 0.55 * d;
    }
    this.scratch.copy(color).multiplyScalar(k);
    for (const p of [a, b, c]) {
      this.positions.push(p[0]!, p[1]!, p[2]!);
      this.colors.push(this.scratch.r, this.scratch.g, this.scratch.b);
    }
  }

  /** Both sides, so a flat piece is never culled. */
  quad(a: readonly number[], b: readonly number[], c: readonly number[], d: readonly number[], color: Color, shade = false): void {
    this.tri(a, b, c, color, shade);
    this.tri(a, c, d, color, shade);
    this.tri(a, c, b, color, shade);
    this.tri(a, d, c, color, shade);
  }

  rect(x0: number, z0: number, x1: number, z1: number, y: number, color: Color): void {
    this.quad([x0, y, z0], [x0, y, z1], [x1, y, z1], [x1, y, z0], color);
  }

  box(cx: number, cz: number, hx: number, hz: number, y0: number, y1: number, color: Color): void {
    this.rect(cx - hx, cz - hz, cx + hx, cz + hz, y1, color);
    this.quad([cx - hx, y0, cz - hz], [cx + hx, y0, cz - hz], [cx + hx, y1, cz - hz], [cx - hx, y1, cz - hz], color, true);
    this.quad([cx - hx, y0, cz + hz], [cx + hx, y0, cz + hz], [cx + hx, y1, cz + hz], [cx - hx, y1, cz + hz], color, true);
    this.quad([cx - hx, y0, cz - hz], [cx - hx, y0, cz + hz], [cx - hx, y1, cz + hz], [cx - hx, y1, cz - hz], color, true);
    this.quad([cx + hx, y0, cz - hz], [cx + hx, y0, cz + hz], [cx + hx, y1, cz + hz], [cx + hx, y1, cz - hz], color, true);
  }

  /** An upright board (one quad each way) centred at (cx, cy, cz), width along the direction (dx, dz). */
  board(cx: number, cy: number, cz: number, w: number, h: number, dx: number, dz: number, color: Color): void {
    this.quad([cx - dx * w / 2, cy - h / 2, cz - dz * w / 2], [cx + dx * w / 2, cy - h / 2, cz + dz * w / 2], [cx + dx * w / 2, cy + h / 2, cz + dz * w / 2], [cx - dx * w / 2, cy + h / 2, cz - dz * w / 2], color);
  }

  geometry(): BufferGeometry {
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new Float32BufferAttribute(this.positions, 3));
    geometry.setAttribute('color', new Float32BufferAttribute(this.colors, 3));
    geometry.computeBoundingSphere();
    return geometry;
  }
}

/** Smooth deterministic noise in [0, 1) from a seed and a 2D point. */
function noise(seed: number, x: number, z: number): number {
  const cell = (i: number, j: number): number => {
    const v = Math.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453;
    return v - Math.floor(v);
  };
  const i = Math.floor(x), j = Math.floor(z);
  const fx = x - i, fz = z - j;
  const u = fx * fx * (3 - 2 * fx), w = fz * fz * (3 - 2 * fz);
  return (cell(i, j) * (1 - u) + cell(i + 1, j) * u) * (1 - w) + (cell(i, j + 1) * (1 - u) + cell(i + 1, j + 1) * u) * w;
}

interface Summit {
  readonly x: number;
  readonly z: number;
  readonly h: number;
  readonly r: number;
}

/**
 * A real mountain: a main summit with shoulders and lesser peaks, sharp ridges running down its flanks (ridged noise),
 * not a cone. Height of the ground at a local point; `smooth` makes soft dunes instead.
 */
function heightField(summits: readonly Summit[], seed: number, smooth: boolean): (x: number, z: number) => number {
  return (x, z) => {
    let best = 0;
    for (const m of summits) {
      const d = Math.hypot(x - m.x, z - m.z) / m.r;
      if (d >= 1) continue;
      if (smooth) {
        best = Math.max(best, m.h * (1 - d * d) ** 1.4);
        continue;
      }
      // Ridges and gullies: folded noise, finer and finer, each octave stronger on the crests of the one before (as erosion leaves them).
      const [bx, bz] = [x + (noise(seed + 5, (x * 2.5) / m.r, (z * 2.5) / m.r) - 0.5) * m.r * 0.5, z + (noise(seed + 6, (x * 2.5) / m.r, (z * 2.5) / m.r) - 0.5) * m.r * 0.5];
      let [sum, weight, amp, f] = [0, 1, 0.55, 2.6 / m.r];
      for (let o = 0; o < 4; o += 1) {
        const fold = (1 - Math.abs(noise(seed + o * 11, bx * f, bz * f) * 2 - 1)) ** 2;
        sum += fold * amp * weight;
        weight = Math.min(1, fold * 1.6);
        amp *= 0.5;
        f *= 2.1;
      }
      best = Math.max(best, m.h * ((0.5 + 0.5 * Math.cos(Math.PI * d)) ** 0.85 * (0.55 + 1.1 * sum)));
    }
    return best;
  };
}

export interface Land {
  readonly positions: number[];
  readonly normals: number[];
  readonly colors: number[];
  readonly index: number[];
}

const clamp01 = (v: number): number => Math.max(0, Math.min(1, v));

export interface Rocks {
  readonly forest: Color;
  readonly rock: Color;
  readonly rockDark: Color;
  readonly snow: Color | null;
  readonly haze: Color;
  readonly fade: number;
}

/** Adds a mountain to `land` and returns its height at a point; `ground` is the height of what it stands on (the bottom of the sea at a cliff). */
export function mountain(land: Land, cx: number, cz: number, r: number, h: number, c: Rocks, seed: number, smooth: boolean, rng: () => number, N: number = MOUNTAIN_GRID.full, ground: (x: number, z: number) => number = () => 0): (x: number, z: number) => number {
  const summits: Summit[] = [{ x: 0, z: 0, h, r: r * 0.95 }];
  const extra = smooth ? 1 : 2 + Math.floor(rng() * 2);
  for (let i = 0; i < extra; i += 1) {
    const a = rng() * Math.PI * 2;
    const d = r * (0.35 + rng() * 0.25);
    summits.push({ x: Math.cos(a) * d, z: Math.sin(a) * d, h: h * (0.5 + rng() * 0.3), r: r * (0.45 + rng() * 0.25) });
  }
  const field = heightField(summits, seed, smooth);
  const step = (2 * r) / N;
  const across = N + 1;
  const base = land.positions.length / 3;
  const heights = new Float32Array(across * across);
  for (let i = 0; i <= N; i += 1) for (let j = 0; j <= N; j += 1) heights[i * across + j] = field(-r + i * step, -r + j * step);
  const at = (i: number, j: number): number => heights[Math.max(0, Math.min(N, i)) * across + Math.max(0, Math.min(N, j))]!;
  const color = new Color();
  for (let i = 0; i <= N; i += 1) {
    for (let j = 0; j <= N; j += 1) {
      const y = at(i, j);
      const [sx, sz] = [(at(i - 1, j) - at(i + 1, j)) / (2 * step), (at(i, j - 1) - at(i, j + 1)) / (2 * step)];
      const long = Math.hypot(sx, 1, sz);
      const flat = 1 / long; // 1 on a flat, 0 on a cliff
      const [x, z] = [cx - r + i * step, cz - r + j * step];
      const f = y / h;
      const n = noise(seed + 9, (x * 14) / r, (z * 14) / r) - 0.5;
      if (smooth) color.copy(c.rock);
      else {
        const layers = 0.5 + 0.5 * Math.sin((f * 46 + n * 5) * 1.0); // beds of rock
        color.copy(c.rock).lerp(c.rockDark, 0.25 + 0.4 * layers * (1 - flat) + 0.5 * Math.max(0, 0.6 - flat));
        const green = clamp01((0.40 + n * 0.22 - f) * 7) * clamp01((flat - 0.42) * 6);
        color.lerp(c.forest, green);
        if (c.snow) color.lerp(c.snow, clamp01((f + n * 0.22 - 0.50) * 9) * clamp01((flat - 0.40) * 5));
      }
      color.multiplyScalar(0.94 + 0.24 * n).lerp(c.haze, c.fade);
      land.positions.push(x, y + ground(x, z) - (y < 0.01 ? 0.02 : 0), z); // the foot goes just under the ground
      land.normals.push(sx / long, flat, sz / long);
      land.colors.push(color.r, color.g, color.b);
    }
  }
  for (let i = 0; i < N; i += 1) {
    for (let j = 0; j < N; j += 1) {
      const q = [i * across + j, (i + 1) * across + j, (i + 1) * across + j + 1, i * across + j + 1] as const;
      if (q.every((v) => heights[v]! < 0.01)) continue;
      const [p0, p1, p2, p3] = q.map((v) => v + base) as [number, number, number, number];
      if (Math.abs(heights[q[0]]! - heights[q[2]]!) < Math.abs(heights[q[1]]! - heights[q[3]]!)) land.index.push(p0, p2, p1, p0, p3, p2);
      else land.index.push(p0, p3, p1, p1, p3, p2); // cut along the ridge, not across it
    }
  }
  return (x, z) => field(x - cx, z - cz);
}

/** Grid cells across one mountain: `low` (headset tier) is a seventh of the triangles, same heights (the field is sampled, not changed). */
export const MOUNTAIN_GRID = { full: 44, low: 16 } as const;

/** Trees tried on each mountain. */
export const FOREST = { full: 420, low: 14 } as const;

export function buildTerritory(city: City, seed: number, look: TerritoryLook, low = false): Territory {
  const half = city.half;
  const STREET_HALF = Math.max(city.streetHalf, city.avenueHalf); // keeps the mountains off the widest exit
  const rng = mulberry32(hashSeed(seed, 'territory'));
  const desert = isDesertLook(look.terrain);
  const terrain = new Color(look.terrain);
  const dark = new Color(look.background);
  const rocks: Rocks = {
    forest: desert ? new Color('#d8b878') : new Color('#47603a').lerp(terrain, 0.12),
    rock: desert ? new Color('#e6cb8f') : new Color('#8d867c'),
    rockDark: desert ? new Color('#b8935a') : new Color('#4d4a50'),
    snow: desert ? null : new Color('#f1f5fa'),
    haze: new Color('#8fb3c9').lerp(dark, 0.25),
    fade: 0,
  };
  const exits = exitsOf(city);
  const soup = new Soup();
  const water = new Soup();
  const land: Land = { positions: [], normals: [], colors: [], index: [] };
  const forest: ForestTree[] = [];
  const signs: TerritorySign[] = [];

  // Mountains: three rows, bigger and taller outward, with a pass wherever a road leaves.
  let outer = half;
  const rows = [
    { start: 1.0, size: 0.09, tall: 0.6, step: 1.1, fade: 0 },
    { start: 1.14, size: 0.12, tall: 0.9, step: 1.2, fade: 0.2 },
    { start: 1.34, size: 0.16, tall: 1.25, step: 1.3, fade: 0.42 },
  ];
  let serial = 0;
  for (const row of rows) {
    let angle = rng() * 0.4;
    while (angle < Math.PI * 2 - 0.2) {
      const r = half * row.size * (0.8 + rng() * 0.5) * city.land.mountainR;
      const dist = half * row.start * (city.land.mountainPush ?? 1) + r * 0.9; // pushed back from the river by the land scale
      const x = Math.cos(angle) * dist;
      const z = Math.sin(angle) * dist;
      angle += (r * row.step) / dist;
      if (exits.some((e) => roadDistance(e, x, z) < r * 0.75 + STREET_HALF * 5)) continue;
      const h = Math.min(r * 0.42, half * 0.13 * row.tall * (0.7 + rng() * 0.6) * (desert ? 0.4 : 1) * city.land.mountainH); // wooded hills: the great mountains stand behind (`great-range.ts`)
      serial += 1;
      const field = mountain(land, x, z, r * (desert ? 1.4 : 1), h, { ...rocks, fade: row.fade }, serial + seed, desert, rng, low ? MOUNTAIN_GRID.low : MOUNTAIN_GRID.full);
      outer = Math.max(outer, dist + r);
      if (desert) continue;
      const wood = mulberry32(hashSeed(seed, `forest-${serial}`)); // its own dice: the headset has fewer trees on the same mountains
      const clumps = Array.from({ length: 11 }, () => [wood() * Math.PI * 2, 0.45 + wood() * 0.5] as const);
      for (let k = 0; k < (low ? FOREST.low : FOREST.full); k += 1) {
        const [ca, cd] = clumps[Math.floor(wood() * clumps.length)]!;
        const loose = k % 3 === 0;
        const a = loose ? wood() * Math.PI * 2 : ca + (wood() + wood() - 1) * 0.42;
        const d = r * (loose ? 0.3 + wood() * 0.65 : Math.min(0.96, cd + (wood() + wood() - 1) * 0.22));
        const px = x + Math.cos(a) * d;
        const pz = z + Math.sin(a) * d;
        const py = field(px, pz);
        const tall = (0.34 + wood() * 0.36) * (1 - (0.3 * py) / h); // 14 to 28 m, at 40 m a unit
        const pick = wood();
        if (py > h * 0.86 || py < 0.01) continue; // up to the bare tops
        const e1 = r * 0.03;
        if (Math.hypot(field(px + e1, pz) - py, field(px, pz + e1) - py) / e1 > 1.7) continue; // none on a cliff
        if (exits.some((e) => roadDistance(e, px, pz) < STREET_HALF * 5)) continue;
        forest.push({ x: px, y: py - 0.03, z: pz, tall, haze: row.fade, pick });
      }
    }
  }

  // Roads that leave the town.
  for (const e of exits) {
    const roadHalf = e.axis === 'x' ? city.streetHalf : city.avenueHalf; // an exit is as wide as the street it continues
    const riverAt = half * 1.95;
    const riverW = 1.4 * city.land.river;
    const strip = (from: number, to: number): void => {
      const [x0, z0] = pointOn(e, from);
      const [x1, z1] = pointOn(e, to);
      const wx = e.axis === 'x' ? 0 : roadHalf;
      const wz = e.axis === 'x' ? roadHalf : 0;
      soup.rect(Math.min(x0, x1) - wx, Math.min(z0, z1) - wz, Math.max(x0, x1) + wx, Math.max(z0, z1) + wz, Y_ROAD, ASPHALT);
    };
    const outer = !city.river; // a town ringed by a river already crossed it by its own bridge: the road goes straight on to the mountains
    if (outer) {
      strip(e.start, riverAt - riverW / 2);
      strip(riverAt + riverW / 2, e.end);
    } else strip(e.start, e.end);
    for (let u = e.start + 0.2; u < e.end; u += 0.6) {
      if (outer && Math.abs(u - riverAt) < riverW) continue;
      const [x0, z0] = pointOn(e, u);
      const [x1, z1] = pointOn(e, u + 0.3);
      soup.rect(Math.min(x0, x1) - (e.axis === 'x' ? 0 : 0.008), Math.min(z0, z1) - (e.axis === 'x' ? 0.008 : 0), Math.max(x0, x1) + (e.axis === 'x' ? 0 : 0.008), Math.max(z0, z1) + (e.axis === 'x' ? 0.008 : 0), Y_MARK, DASH);
    }
    // The river across the road, a bridge over it (a town with a river ring has its own).
    if (outer) {
    const [rx, rz] = pointOn(e, riverAt);
    const long = half * 0.4;
    if (e.axis === 'x') water.rect(rx - riverW / 2, rz - long, rx + riverW / 2, rz + long, Y_WATER, RIVER);
    else water.rect(rx - long, rz - riverW / 2, rx + long, rz + riverW / 2, Y_WATER, RIVER);
    const [bx0, bz0] = pointOn(e, riverAt - riverW / 2 - 0.1);
    const [bx1, bz1] = pointOn(e, riverAt + riverW / 2 + 0.1);
    const ox = e.axis === 'x' ? 0 : roadHalf + 0.02;
    const oz = e.axis === 'x' ? roadHalf + 0.02 : 0;
    soup.rect(Math.min(bx0, bx1) - ox, Math.min(bz0, bz1) - oz, Math.max(bx0, bx1) + ox, Math.max(bz0, bz1) + oz, DECK_Y, ASPHALT);
    for (const s of [-1, 1]) {
      soup.quad([bx0 + s * ox, 0, bz0 + s * oz], [bx1 + s * ox, 0, bz1 + s * oz], [bx1 + s * ox, DECK_Y + 0.05, bz1 + s * oz], [bx0 + s * ox, DECK_Y + 0.05, bz0 + s * oz], CONCRETE, true);
    }
    }
    // Road posts and direction plaques.
    for (let u = e.start + 0.6; u < e.end; u += 1.2) {
      if (outer && Math.abs(u - riverAt) < riverW) continue;
      for (const s of [-1, 1]) {
        const [px, pz] = pointOn(e, u);
        soup.box(px + (e.axis === 'x' ? 0 : s * (roadHalf + 0.05)), pz + (e.axis === 'x' ? s * (roadHalf + 0.05) : 0), 0.012, 0.012, 0, 0.09, POST);
      }
    }
    for (let u = e.start + half * 0.35; u < e.end - 1; u += half * 0.4) {
      if (outer && Math.abs(u - riverAt) < riverW * 1.5) continue;
      const s = Math.floor(u / half) % 2 === 0 ? 1 : -1;
      const [px, pz] = pointOn(e, u);
      const cx = px + (e.axis === 'x' ? 0 : s * (roadHalf + 0.3));
      const cz = pz + (e.axis === 'x' ? s * (roadHalf + 0.3) : 0);
      soup.box(cx, cz, 0.018, 0.018, 0, 0.5, CONCRETE_DARK);
      // The plaque faces the traveller on the road: its width runs across the road.
      soup.board(cx, 0.52, cz, 0.42, 0.2, e.axis === 'x' ? 0 : 1, e.axis === 'x' ? 1 : 0, BOARD);
      soup.board(cx, 0.52, cz, 0.46, 0.24, e.axis === 'x' ? 0 : 1, e.axis === 'x' ? 1 : 0, BOARD_EDGE);
    }
    // The gate: one tall sign on each side of the main roads, back to back (what the traveller reads, and the welcome).
    if (Math.abs(e.at) < half * 0.1) {
      const u = e.start + 0.9;
      const [px, pz] = pointOn(e, u);
      const off = roadHalf + 0.55;
      const cx = px + (e.axis === 'x' ? 0 : off);
      const cz = pz + (e.axis === 'x' ? off : 0);
      soup.box(cx, cz, 0.03, 0.03, 0, 0.95, CONCRETE_DARK);
      const nx = e.axis === 'x' ? -e.dir : 0;
      const nz = e.axis === 'x' ? 0 : -e.dir;
      signs.push({ text: 'SAFE TRAVELS', x: cx, z: cz, y: 1.05, nx, nz });
      signs.push({ text: 'WELCOME', x: cx, z: cz, y: 1.05, nx: -nx, nz: -nz });
    }
  }

  const mountains = new BufferGeometry();
  mountains.setAttribute('position', new Float32BufferAttribute(land.positions, 3));
  mountains.setAttribute('normal', new Float32BufferAttribute(land.normals, 3));
  mountains.setAttribute('color', new Float32BufferAttribute(land.colors, 3));
  mountains.setAttribute('aHollow', new Float32BufferAttribute(new Float32Array(land.positions.length / 3).fill(0.75), 1));
  mountains.setIndex(land.index);
  mountains.computeBoundingBox();
  mountains.computeBoundingSphere();
  return { geometry: soup.geometry(), water: water.geometry(), mountains, forest, signs, outer };
}
