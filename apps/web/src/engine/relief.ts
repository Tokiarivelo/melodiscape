/**
 * The shape of a mountain, as numbers: the view builds its ground from it (`territory-geometry.ts`, `coast-geometry.ts`), the engine plans the
 * cable car of the island over it (`coast-cable.ts`) and keeps the camera out of it. Pure in the seed.
 */
import { coastHeight, type Coast } from './coast';
import { hashSeed, mulberry32 } from './prng';

/** Smooth deterministic noise in [0, 1) from a seed and a 2D point. */
export function noise(seed: number, x: number, z: number): number {
  const cell = (i: number, j: number): number => {
    const v = Math.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453;
    return v - Math.floor(v);
  };
  const i = Math.floor(x), j = Math.floor(z);
  const fx = x - i, fz = z - j;
  const u = fx * fx * (3 - 2 * fx), w = fz * fz * (3 - 2 * fz);
  return (cell(i, j) * (1 - u) + cell(i + 1, j) * u) * (1 - w) + (cell(i, j + 1) * (1 - u) + cell(i + 1, j + 1) * u) * w;
}

export interface Summit {
  readonly x: number;
  readonly z: number;
  readonly h: number;
  readonly r: number;
}

/**
 * A real mountain: a main summit with shoulders and lesser peaks, sharp ridges running down its flanks (ridged noise),
 * not a cone. Height of the ground at a local point; `smooth` makes soft dunes instead.
 */
export function heightField(summits: readonly Summit[], seed: number, smooth: boolean): (x: number, z: number) => number {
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

/** The summits of a mountain of radius `r` and height `h` about its centre: the main one, its shoulders and lesser peaks. */
export function summitsOf(r: number, h: number, smooth: boolean, rng: () => number): Summit[] {
  const summits: Summit[] = [{ x: 0, z: 0, h, r: r * 0.95 }];
  const extra = smooth ? 1 : 2 + Math.floor(rng() * 2);
  for (let i = 0; i < extra; i += 1) {
    const a = rng() * Math.PI * 2;
    const d = r * (0.35 + rng() * 0.25);
    summits.push({ x: Math.cos(a) * d, z: Math.sin(a) * d, h: h * (0.5 + rng() * 0.3), r: r * (0.45 + rng() * 0.25) });
  }
  return summits;
}

/** Fields of the mountains already met: a town and its views ask for the same one. */
const known = new WeakMap<Coast, (x: number, z: number) => number>();

/** The generator the mountains of an island draw their summits from, and the seed of the folds of peak `i`: the view and the engine use the same. */
export const islandRng = (seed: number): (() => number) => mulberry32(hashSeed(seed, 'island'));
export const peakSeed = (seed: number, i: number): number => seed + 31 * (i + 1);

/** Height of the ground of an island: its mountain and hills above the streets, the beach and the bottom of the sea. */
export function islandGround(coast: Coast): (x: number, z: number) => number {
  let at = known.get(coast);
  if (!at) {
    const rng = islandRng(coast.seed);
    const fields = coast.peaks.map((p, i) => ({ p, field: heightField(summitsOf(p.r, p.h, false, rng), peakSeed(coast.seed, i), false) }));
    at = (x, z) => coastHeight(coast, x, z) + Math.max(0, ...fields.map(({ p, field }) => (Math.hypot(x - p.x, z - p.z) < p.r * 1.5 ? field(x - p.x, z - p.z) : 0)));
    known.set(coast, at);
  }
  return at;
}
