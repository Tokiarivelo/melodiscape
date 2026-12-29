/**
 * Smooth noise in space, drawn once in a small cube that repeats. A shader reads one point of it where it used to work out eight random numbers: the same kind of cloud, many
 * times cheaper for the graphics card of a phone.
 */
import { Data3DTexture, LinearFilter, RedFormat, RepeatWrapping, UnsignedByteType } from 'three';

/** Cells along a side before it repeats. */
export const NOISE_CELLS = 64;

/** The number (0 to 1) of a cell: always the same, so that a mountain is the same at each visit. */
export function noiseCell(x: number, y: number, z: number): number {
  let h = Math.imul(x, 0x8da6b343) ^ Math.imul(y, 0xd8163841) ^ Math.imul(z, 0xcb1ab31f);
  h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d);
  h = Math.imul(h ^ (h >>> 12), 0x297a2d39);
  return ((h ^ (h >>> 15)) >>> 0) / 4294967296;
}

let shared: Data3DTexture | null = null;
/** One for the whole page; never freed, like the tile of the ground. */
export function noiseTexture(): Data3DTexture {
  if (shared) return shared;
  const n = NOISE_CELLS;
  const data = new Uint8Array(n * n * n);
  for (let z = 0, i = 0; z < n; z += 1) for (let y = 0; y < n; y += 1) for (let x = 0; x < n; x += 1, i += 1) data[i] = Math.floor(noiseCell(x, y, z) * 256);
  shared = new Data3DTexture(data, n, n, n);
  shared.format = RedFormat;
  shared.type = UnsignedByteType;
  shared.minFilter = shared.magFilter = LinearFilter;
  shared.wrapS = shared.wrapT = shared.wrapR = RepeatWrapping;
  shared.unpackAlignment = 1;
  shared.needsUpdate = true;
  return shared;
}

/** GLSL: `mwNoise3(p)`, from 0 to 1, one cell for one unit of `p`. The uniform is `uMwNoise`. */
export const NOISE_GLSL = /* glsl */ `
uniform highp sampler3D uMwNoise;
float mwNoise3(vec3 p) { vec3 i = floor(p), f = p - i; return texture(uMwNoise, (i + f * f * (3.0 - 2.0 * f) + 0.5) / ${NOISE_CELLS.toFixed(1)}).r; }
`;
