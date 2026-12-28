/**
 * The matters of the ground seen from the height of a walker, drawn once by this file (no picture is loaded) and laid as a tile of 0.8 m: sharper than noise worked out for
 * each pixel, and many times cheaper on a phone. Each channel has a mean of about one half, which is what is left of it far away.
 *   red    blades of grass from above, dark at the root, pale at the tip
 *   green  chippings of stone in tar, 4 to 11 mm
 *   blue   the grain of concrete and sand, with its pits
 *   alpha  soft clouds of every size: wear, damp, clumps
 */
import { DataTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, RGBAFormat, UnsignedByteType } from 'three';

export const SOIL_SIZE = 512;
/** Real metres along one side of the tile. */
export const SOIL_METRES = 0.8;

/** Numbers from 0 to 1, always the same: the ground is the same at each visit. */
function dice(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Smooth noise that joins at the edges of the tile, `cells` along a side; added to `out` times `amount`. */
function cloud(out: Float32Array, size: number, cells: number, amount: number, roll: () => number): void {
  const knots = Float32Array.from({ length: cells * cells }, () => roll() - 0.5);
  const step = Array.from({ length: size }, (_, i) => {
    const q = (i / size) * cells;
    const a = Math.floor(q);
    const f = q - a;
    return [a % cells, (a + 1) % cells, f * f * (3 - 2 * f)] as const;
  });
  for (let y = 0; y < size; y += 1) {
    const [y0, y1, fy] = step[y]!;
    for (let x = 0; x < size; x += 1) {
      const [x0, x1, fx] = step[x]!;
      const top = knots[y0 * cells + x0]! * (1 - fx) + knots[y0 * cells + x1]! * fx;
      const low = knots[y1 * cells + x0]! * (1 - fx) + knots[y1 * cells + x1]! * fx;
      out[y * size + x]! += amount * (top * (1 - fy) + low * fy);
    }
  }
}

function blades(size: number): Float32Array {
  const roll = dice(11);
  const out = new Float32Array(size * size).fill(0.14);
  const height = new Float32Array(size * size);
  const count = Math.round((size * size) / 34);
  for (let n = 0; n < count; n += 1) {
    const rise = 0.35 + 0.65 * (n / count); // the last ones stand above the others
    let [x, y, turn] = [roll() * size, roll() * size, roll() * Math.PI * 2];
    const long = 14 + 26 * roll();
    const wide = 1.0 + 1.1 * roll();
    const bend = (roll() - 0.5) * 0.05;
    const own = 0.75 + 0.5 * roll();
    for (let s = 0; s < long; s += 0.8) {
      const along = s / long;
      const half = wide * (1 - along * along);
      const side = [-Math.sin(turn), Math.cos(turn)] as const;
      for (let w = -half; w <= half; w += 0.7) {
        const at = ((Math.round(y + side[1] * w) + size * 4) % size) * size + ((Math.round(x + side[0] * w) + size * 4) % size);
        const h = rise * (0.25 + 0.75 * along);
        if (h < height[at]!) continue;
        height[at] = h;
        out[at] = own * (0.16 + 0.62 * along * rise + (w > half * 0.35 ? -0.07 : 0.03)); // the fold down the middle: one half in the shade
      }
      x += Math.cos(turn) * 0.8;
      y += Math.sin(turn) * 0.8;
      turn += bend;
    }
  }
  return out;
}

function chippings(size: number): Float32Array {
  const roll = dice(29);
  const cells = Math.round(size / 5);
  const cell = size / cells;
  const stones = Array.from({ length: cells * cells }, () => ({ x: roll(), y: roll(), tone: roll() < 0.13 ? 0.75 + 0.5 * roll() : 0.3 + 0.36 * roll(), big: 0.7 + 0.6 * roll() }));
  const out = new Float32Array(size * size);
  for (let y = 0; y < size; y += 1) {
    for (let x = 0; x < size; x += 1) {
      const [qx, qy] = [(x + 0.5) / cell, (y + 0.5) / cell];
      const [cx, cy] = [Math.floor(qx), Math.floor(qy)];
      let [first, second, tone] = [9, 9, 0];
      for (let j = -1; j <= 1; j += 1) {
        for (let i = -1; i <= 1; i += 1) {
          const s = stones[((cy + j + cells) % cells) * cells + ((cx + i + cells) % cells)]!;
          const d = Math.hypot(cx + i + s.x - qx, cy + j + s.y - qy) / s.big;
          if (d < first) [second, first, tone] = [first, d, s.tone];
          else if (d < second) second = d;
        }
      }
      const inside = Math.min(1, (second - first) * 3.2); // tar between the stones
      out[y * size + x] = 0.17 + (tone - 0.17) * inside;
    }
  }
  return out;
}

function grain(size: number): Float32Array {
  const roll = dice(47);
  const out = new Float32Array(size * size).fill(0.5);
  for (const [cells, amount] of [[size, 0.34], [size / 2, 0.3], [size / 4, 0.16], [size / 16, 0.12]] as const) cloud(out, size, cells, amount, roll);
  for (let n = 0; n < size * 1.2; n += 1) { // pits
    const [x, y, r] = [roll() * size, roll() * size, 0.8 + 1.8 * roll() ** 3];
    for (let j = -3; j <= 3; j += 1) for (let i = -3; i <= 3; i += 1) if (Math.hypot(i, j) <= r) out[((Math.floor(y) + j + size) % size) * size + ((Math.floor(x) + i + size) % size)]! -= 0.22;
  }
  return out;
}

function clouds(size: number): Float32Array {
  const roll = dice(83);
  const out = new Float32Array(size * size).fill(0.5);
  for (const [cells, amount] of [[4, 0.55], [9, 0.45], [21, 0.36], [47, 0.28], [101, 0.22], [230, 0.16]] as const) cloud(out, size, cells, amount, roll);
  return out;
}

/** The four matters, four bytes a point. The mean of each channel is brought to one half. */
export function drawSoil(size = SOIL_SIZE): Uint8Array<ArrayBuffer> {
  const data = new Uint8Array(size * size * 4);
  [blades(size), chippings(size), grain(size), clouds(size)].forEach((channel, c) => {
    const lift = 0.5 - channel.reduce((a, b) => a + b, 0) / channel.length;
    for (let i = 0; i < channel.length; i += 1) data[i * 4 + c] = Math.max(0, Math.min(255, Math.round((channel[i]! + lift) * 255)));
  });
  return data;
}

let shared: DataTexture | null = null;
/** One for the whole page; never freed, like the sprigs of the trees. */
export function soilTexture(): DataTexture {
  if (shared) return shared;
  shared = new DataTexture(drawSoil(), SOIL_SIZE, SOIL_SIZE, RGBAFormat, UnsignedByteType);
  shared.wrapS = RepeatWrapping;
  shared.wrapT = RepeatWrapping;
  shared.magFilter = LinearFilter;
  shared.minFilter = LinearMipmapLinearFilter;
  shared.generateMipmaps = true;
  shared.anisotropy = 8; // the ground is seen at a slant: without it, it is a blur a few steps away
  shared.needsUpdate = true;
  return shared;
}
