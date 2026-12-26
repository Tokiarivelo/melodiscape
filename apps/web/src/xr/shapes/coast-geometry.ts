/**
 * The island of the plan `coast` (`engine/coast.ts`) and the sea round it: grass, promenade, dunes, dry and wet sand, the bottom of the
 * sea; the quay and the two breakwaters of the harbour; the mountain with its woods; islets near and islands far away; one sheet of water
 * from the beach to the horizon that knows how far each of its points is from the shore (`aShore`: surf, clear shallows).
 */
import { BufferGeometry, Color, Float32BufferAttribute } from 'three';
import { beachAt, breakwater, COAST_STEPS, coastHeight, edgeAt, shoreAt, type Coast } from '@/engine/coast';
import { hashSeed, mulberry32 } from '@/engine/prng';
import { Builder, DAY_TONE, type CityTone } from './ground-builder';
import { rock, ROCKS, tuft } from './city-geometry';
import { mountain, MOUNTAIN_GRID, type ForestTree, type Land, type Rocks, type Territory } from './territory-geometry';
import { islandRng, peakSeed } from '@/engine/relief';
import { underCable } from '@/engine/coast-cable';

const TAU = Math.PI * 2;
/** The sheet of water ends here (plate units, times the scale): five kilometres, lost in the air long before. */
const SEA_REACH = 520;
/** The land lies this far under the blocks and the streets drawn on it. */
const UNDER = 0.003;

const GRASS = new Color('#7da254');
const LAWN = new Color('#6f9a48');
const PAVING = new Color('#b9b4a8');
const QUAY = new Color('#aaa59b');
const DUNE = new Color('#b3b272');
const DRY = new Color('#ecdcb4');
const PALE = new Color('#f1e4c2');
const DAMP = new Color('#cdb487');
const WET = new Color('#a98f66');
const BOTTOM = new Color('#cdbd8e');
const DEEP_BOTTOM = new Color('#5f8a86');
const STONE = new Color('#b7b2a7');
const SHALLOW = new Color('#7fe0d8');
const TURQUOISE = new Color('#3fb9c4');
const OPEN_SEA = new Color('#1c6a9c');
const HIGH_SEA = new Color('#155382');

/** From the back of the beach (0) to the water line (1): share, colour. */
const SANDS: readonly (readonly [number, Color])[] = [[0, DUNE], [0.05, DRY], [0.2, PALE], [0.42, DRY], [0.62, DRY], [0.76, DAMP], [0.88, WET], [1, WET]];
/** Under the water: distance from the water line (times the scale), colour. */
const BEDS: readonly (readonly [number, Color])[] = [[0.3, DAMP], [0.8, BOTTOM], [2, BOTTOM], [5, DEEP_BOTTOM]];

/** Joins ring `prev` to ring `next`, both `COAST_STEPS` long, facing up. */
function stitch(index: number[], prev: readonly number[], next: readonly number[]): void {
  const n = prev.length;
  for (let i = 0; i < n; i += 1) {
    const j = (i + 1) % n;
    index.push(prev[i]!, prev[j]!, next[i]!, next[i]!, prev[j]!, next[j]!);
  }
}

function landOf(b: Builder, coast: Coast): void {
  const k = coast.scale;
  const angles = Array.from({ length: COAST_STEPS }, (_, i) => (i / COAST_STEPS) * TAU);
  const ring = (r: (a: number) => number, y: (a: number, r: number) => number, c: (a: number) => Color): number[] =>
    angles.map((a) => {
      const at = r(a);
      return b.vertex(Math.cos(a) * at, y(a, at), Math.sin(a) * at, c(a));
    });
  const flat = (): number => -UNDER;
  const wave = (a: number, n: number): number => 0.5 + 0.5 * Math.sin(a * n + n);
  const mixed = new Color();
  const quayed = (a: number): number => 1 - Math.min(1, Math.max(0, (Math.abs(Math.atan2(Math.sin(a - coast.harbour.angle), Math.cos(a - coast.harbour.angle))) - coast.harbour.half) / 0.05));
  // Grass under the town, then the promenade between the coast road and the beach.
  const centre = b.vertex(0, -UNDER, 0, GRASS);
  let last = ring((a) => edgeAt(coast, a) * 0.5, flat, () => GRASS);
  for (let i = 0; i < COAST_STEPS; i += 1) b.indices.push(centre, last[(i + 1) % COAST_STEPS]!, last[i]!);
  const add = (next: number[]): void => {
    stitch(b.indices, last, next);
    last = next;
  };
  add(ring((a) => edgeAt(coast, a) + 0.1 * k, flat, () => LAWN));
  const paved = (a: number): boolean => beachAt(coast, a) - edgeAt(coast, a) < 1.6 * k; // wider on the side of the mountain: meadow there
  add(ring((a) => edgeAt(coast, a) + 0.3 * k, flat, (a) => (paved(a) ? PAVING : LAWN)));
  add(ring((a) => beachAt(coast, a) - 0.02 * k, flat, (a) => (quayed(a) > 0.5 ? QUAY : paved(a) ? PAVING : GRASS)));
  // Sand: the bands never run as clean lines.
  for (const [share, colour] of SANDS) {
    const wander = share > 0 && share < 0.7 ? 0.09 : share < 0.95 ? 0.03 : 0;
    add(ring(
      (a) => {
        const back = beachAt(coast, a);
        return back + (shoreAt(coast, a) - back) * Math.min(1, share + wander * (wave(a, 23) + wave(a, 61) - 1));
      },
      (a, r) => coastHeight(coast, Math.cos(a) * r, Math.sin(a) * r),
      (a) => mixed.copy(colour).lerp(QUAY, quayed(a)).multiplyScalar(0.96 + 0.07 * wave(a, 37)),
    ));
  }
  for (const [out, colour] of BEDS) add(ring((a) => shoreAt(coast, a) + out * k, (a, r) => coastHeight(coast, Math.cos(a) * r, Math.sin(a) * r), () => colour));
}

/** A breakwater on each side of the harbour mouth: its crown and its core. The boulders are models (`engine/beach.ts`); a headset has plain ones. */
function breakwaters(b: Builder, coast: Coast, low: boolean): void {
  const k = coast.scale;
  const top = 0.05 * k, half = 0.1 * k, foot = 0.34 * k, foundation = coast.sea - 0.1 * k;
  for (const side of [-1, 1] as const) {
    const path = breakwater(coast, side);
    let along = 0;
    for (let i = 1; i < path.length; i += 1) {
      const [ax, az] = path[i - 1]!;
      const [bx, bz] = path[i]!;
      const len = Math.hypot(bx - ax, bz - az);
      const nx = -(bz - az) / len;
      const nz = (bx - ax) / len;
      const at = (px: number, pz: number, off: number, y: number): [number, number, number] => [px + nx * off, y, pz + nz * off];
      b.quad([at(ax, az, -half, top), at(ax, az, half, top), at(bx, bz, half, top), at(bx, bz, -half, top)], STONE);
      for (const s of [-1, 1]) b.quad([at(ax, az, s * half, top), at(bx, bz, s * half, top), at(bx, bz, s * foot, foundation), at(ax, az, s * foot, foundation)], ROCKS[0]!);
      for (let u = 0; low && u < len; u += 0.075 * k, along += 1) {
        for (const s of [-1, 1]) {
          const n = along * 2 + (s > 0 ? 1 : 0) + (side > 0 ? 5000 : 0);
          const out = half + (0.05 + 0.2 * ((n * 0.618) % 1)) * k;
          const [x, , z] = at(ax + ((bx - ax) * u) / len, az + ((bz - az) * u) / len, s * out, 0);
          const size = (0.045 + 0.05 * ((n * 0.37) % 1)) * k;
          rock(b, x, z, size, size * 1.25, n, ROCKS[n % ROCKS.length]!, top - ((out - half) / (foot - half)) * (top - foundation) - size * 0.55);
        }
      }
    }
  }
}

/** Grass on the dune; for a headset also plain boulders along the water, heaped where the shore has no beach (models elsewhere). */
function shoreRocks(b: Builder, coast: Coast, seed: number, low: boolean): void {
  const k = coast.scale;
  const rng = mulberry32(hashSeed(seed, 'coast-rocks'));
  const count = Math.round((coast.outer * TAU) / (0.22 * k));
  for (let i = 0; low && i < count; i += 1) {
    const a = rng() * TAU;
    const shore = shoreAt(coast, a);
    const bare = shore - beachAt(coast, a) < 0.6 * k;
    if (Math.abs(Math.atan2(Math.sin(a - coast.harbour.angle), Math.cos(a - coast.harbour.angle))) < coast.harbour.half + 0.06) continue;
    if (!bare && rng() > 0.13) continue;
    const r = shore + (bare ? -0.12 + 0.5 * rng() : -0.1 + 0.35 * rng()) * k;
    const size = (bare ? 0.07 + 0.24 * rng() * rng() : 0.03 + 0.09 * rng() * rng()) * k;
    const x = Math.cos(a) * r;
    const z = Math.sin(a) * r;
    rock(b, x, z, size, size * (0.7 + 0.6 * rng()), i, ROCKS[Math.floor(rng() * ROCKS.length)]!, coastHeight(coast, x, z) - size * 0.2);
  }
  for (let i = 0; i < count * 2; i += 1) {
    const a = rng() * TAU;
    const back = beachAt(coast, a);
    const sand = shoreAt(coast, a) - back;
    if (sand < 0.6 * k) continue;
    const r = back + sand * (0.01 + 0.12 * rng() * rng());
    const x = Math.cos(a) * r;
    const z = Math.sin(a) * r;
    tuft(b, x, z, i, coastHeight(coast, x, z));
  }
}

/** The water: rings that follow the shore, then widen into circles far out, to `reach` from the shore. */
export function buildSea(coast: Coast, tone: CityTone = DAY_TONE, reach = SEA_REACH): BufferGeometry {
  const k = coast.scale;
  const outs = [-0.35, 0, 0.12, 0.3, 0.6, 1.1, 1.9, 3.2, 5.5, 9, 15, 26, 45, 80, 150, 280, SEA_REACH].filter((d) => d <= reach);
  const position: number[] = [];
  const color: number[] = [];
  const shore: number[] = [];
  const index: number[] = [];
  const c = new Color();
  outs.forEach((d, n) => {
    const round = Math.min(1, Math.max(0, (d - 9) / 60));
    for (let i = 0; i < COAST_STEPS; i += 1) {
      const a = (i / COAST_STEPS) * TAU;
      const r = coast.shore[i]! * (1 - round) + coast.outer * round + d * k;
      position.push(Math.cos(a) * r, coast.sea, Math.sin(a) * r);
      if (d < 1.9) c.copy(SHALLOW).lerp(TURQUOISE, Math.max(0, d) / 1.9);
      else if (d < 9) c.copy(TURQUOISE).lerp(OPEN_SEA, (d - 1.9) / 7.1);
      else c.copy(OPEN_SEA).lerp(HIGH_SEA, Math.min(1, (d - 9) / 60));
      c.multiplyScalar(tone.gain).lerp(tone.tint, tone.tintAmount * 0.5);
      color.push(c.r, c.g, c.b);
      shore.push(d * k);
      if (n === 0) continue;
      const j = (i + 1) % COAST_STEPS;
      const p = (n - 1) * COAST_STEPS;
      const q = n * COAST_STEPS;
      index.push(p + i, p + j, q + i, q + i, p + j, q + j);
    }
  });
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(position, 3));
  geometry.setAttribute('color', new Float32BufferAttribute(color, 3));
  geometry.setAttribute('aShore', new Float32BufferAttribute(shore, 1));
  geometry.setIndex(index);
  return geometry;
}

const PAINT: Rocks = { forest: new Color('#3f6136'), rock: new Color('#8f877a'), rockDark: new Color('#514c4a'), snow: null, haze: new Color('#8fb3c9'), fade: 0 };
/** Trees a square plate unit of woodland. */
const WOOD = { full: 17, low: 0.6 } as const;
/** Islets close by, then islands under the horizon: distance (outer radii of the island), radius and height (plate units). */
const ISLETS = [[1.5, 1.7, 0.9], [1.8, 2.5, 1.5], [2.2, 1.4, 0.75], [2.45, 3.3, 1.8], [5, 9, 2.3], [6.8, 14, 3.6], [8.6, 11, 2.6], [10.8, 24, 6.2], [13, 17, 4]] as const;
const NEAR_ISLETS = 4;

export function buildIsland(coast: Coast, seed: number, tone: CityTone = DAY_TONE, low = false): Territory {
  const k = coast.scale;
  const ground = new Builder(tone);
  landOf(ground, coast);
  breakwaters(ground, coast, low);
  shoreRocks(ground, coast, seed, low);
  const land: Land = { positions: [], normals: [], colors: [], index: [] };
  const rng = islandRng(seed);
  const bottom = (x: number, z: number): number => coastHeight(coast, x, z);
  const heights = coast.peaks.map((p, i) => mountain(land, p.x, p.z, p.r, p.h, PAINT, peakSeed(seed, i), false, rng, low ? 32 : i === 0 ? 150 : 90, bottom));
  const heightAt = (x: number, z: number): number => Math.max(...heights.map((f) => f(x, z)));

  // Woods on the mountain and round its foot, clearings between them.
  const forest: ForestTree[] = [];
  const wood = mulberry32(hashSeed(seed, 'island-wood'));
  const main = coast.peaks[0]!;
  const spread = Math.max(...coast.peaks.map((p) => Math.hypot(p.x - main.x, p.z - main.z) + p.r)) + 1.5 * k;
  const tries = Math.round(((low ? WOOD.low : WOOD.full) * Math.PI * spread * spread) / (k * k));
  for (let i = 0; i < tries; i += 1) {
    const a = wood() * TAU;
    const d = Math.sqrt(wood()) * spread;
    const x = main.x + Math.cos(a) * d;
    const z = main.z + Math.sin(a) * d;
    const size = wood();
    const pick = wood();
    const chance = wood();
    const at = Math.atan2(z, x);
    const r = Math.hypot(x, z);
    if (r < edgeAt(coast, at) + 0.55 * k) continue; // the coast road keeps its verge
    const up = heightAt(x, z);
    if ((up < 0.02 * k && r > beachAt(coast, at) - 0.15 * k) || up > main.h * 0.8) continue;
    const clump = 0.5 + 1.3 * Math.sin((x * 1.7) / k + 2) * Math.sin((z * 1.3) / k + 1) + up / (main.h * 0.3);
    if (chance > 0.35 + 0.65 * Math.min(1, Math.max(0, clump))) continue;
    const e = 0.08 * k;
    if (Math.hypot(heightAt(x + e, z) - up, heightAt(x, z + e) - up) / e > 2.1) continue; // none on a cliff
    const tall = (0.3 + 0.34 * size) * (1 - (0.25 * up) / main.h) * k;
    if (underCable(coast, x, up + bottom(x, z), z, tall)) continue;
    forest.push({ x, y: up + bottom(x, z) - 0.02 * k, z, tall, haze: 0, pick });
  }

  let outer = coast.outer;
  ISLETS.forEach(([far, r, h], i) => {
    const a = main.angle + 0.55 + i * 2.399 + 0.5 * rng(); // by the golden angle: never two in a line
    const dist = coast.outer * far;
    const x = Math.cos(a) * dist;
    const z = Math.sin(a) * dist;
    const size = r * k;
    const tall = h * k;
    const field = mountain(land, x, z, size, tall, PAINT, seed + 977 * (i + 1), false, rng, low ? MOUNTAIN_GRID.low : MOUNTAIN_GRID.full, () => coast.sea - 0.05 * k);
    if (i >= NEAR_ISLETS) return;
    outer = Math.max(outer, dist + size);
    const n = Math.round((low ? 2 : 26) * r * r);
    for (let t = 0; t < n; t += 1) {
      const b = wood() * TAU;
      const d = Math.sqrt(wood()) * size;
      const tx = x + Math.cos(b) * d;
      const tz = z + Math.sin(b) * d;
      const up = field(tx, tz);
      const pick = wood();
      const grown = wood();
      if (up < 0.14 * k || up > tall * 0.9) continue;
      forest.push({ x: tx, y: up + coast.sea - 0.07 * k, z: tz, tall: (0.22 + 0.2 * grown) * k, haze: 0, pick });
    }
  });

  const mountains = new BufferGeometry();
  mountains.setAttribute('position', new Float32BufferAttribute(land.positions, 3));
  mountains.setAttribute('normal', new Float32BufferAttribute(land.normals, 3));
  mountains.setAttribute('color', new Float32BufferAttribute(land.colors, 3));
  mountains.setAttribute('aHollow', new Float32BufferAttribute(new Float32Array(land.positions.length / 3).fill(0.75), 1));
  mountains.setIndex(land.index);
  mountains.computeBoundingBox();
  mountains.computeBoundingSphere();
  return { geometry: ground.geometry(), water: buildSea(coast, tone), mountains, forest, signs: [], outer };
}
