/**
 * One picture of four twigs, drawn by numbers when it is first asked for (no file): red = light on each leaf and its veins,
 * alpha = where there is a leaf. A crown is made of cards that each show one twig, so a tree has tens of thousands of leaves
 * for a few thousand triangles. Quarters (u, v from the bottom left): broad leaves, small leaves; needles, blades of grass.
 */
import { DataTexture, LinearFilter, LinearMipmapLinearFilter, RGBAFormat, UnsignedByteType } from 'three';

export const SPRIG_SIZE = 512;
/** Lower left corner of each drawing, in shares of the picture (each is 0.5 wide). */
export const SPRIGS = { broad: [0, 0], small: [0.5, 0], needle: [0, 0.5], blade: [0.5, 0.5] } as const;

interface Leaf {
  readonly x: number;
  readonly y: number;
  readonly angle: number;
  readonly long: number;
  readonly wide: number;
  readonly light: number;
}

const rand = (n: number): number => {
  const s = Math.sin(n * 127.1 + 11.7) * 43758.5453;
  return s - Math.floor(s);
};

function leavesOf(kind: keyof typeof SPRIGS): Leaf[] {
  const out: Leaf[] = [];
  const add = (x: number, y: number, angle: number, long: number, wide: number): void => void out.push({ x, y, angle, long, wide, light: 0.35 + 0.6 * rand(out.length + 3) });
  if (kind === 'broad') {
    for (let i = 0; i < 7; i += 1) for (const side of [-1, 1]) add(0.5 + side * 0.01, 0.10 + i * 0.105, Math.PI / 2 - side * (0.95 - i * 0.06 + 0.2 * rand(i * 2 + side)), 0.36 - Math.abs(i - 2.5) * 0.026, 0.088);
    add(0.5, 0.74, Math.PI / 2, 0.24, 0.08);
  } else if (kind === 'small') {
    for (let i = 0; i < 10; i += 1) for (const side of [-1, 1]) add(0.5 + 0.03 * Math.sin(i * 0.8), 0.08 + i * 0.083 + (side > 0 ? 0.03 : 0), Math.PI / 2 - side * (0.75 + 0.45 * rand(i * 2 + side)), 0.17 + 0.17 * rand(i * 5 + side), 0.036);
    add(0.5, 0.88, Math.PI / 2, 0.11, 0.03);
  } else if (kind === 'needle') {
    for (let i = 0; i < 34; i += 1) for (const side of [-1, 1]) add(0.5, 0.03 + i * 0.026, Math.PI / 2 - side * (0.75 + 0.25 * rand(i * 2 + side)), 0.27 - i * 0.0045, 0.0085);
    for (const side of [-1, 1]) for (let i = 0; i < 16; i += 1) for (const s2 of [-1, 1]) add(0.5 + side * (0.03 + i * 0.019), 0.22 + i * 0.017, Math.PI / 2 - side * 0.85 - s2 * 0.8, 0.13, 0.008);
  } else {
    for (let i = 0; i < 17; i += 1) add(0.32 + 0.022 * i + 0.02 * rand(i), 0, Math.PI / 2 + (8 - i) * 0.055 + 0.16 * (rand(i + 40) - 0.5), 0.62 + 0.36 * rand(i + 9), 0.013);
  }
  return out;
}

/** RGBA bytes of the picture (`size` squared). */
export function drawSprigs(size = SPRIG_SIZE): Uint8Array {
  const data = new Uint8Array(size * size * 4);
  for (let i = 0; i < size * size; i += 1) data.set([128, 128, 128, 0], i * 4);
  const half = size / 2;
  for (const kind of Object.keys(SPRIGS) as (keyof typeof SPRIGS)[]) {
    const [ox, oy] = SPRIGS[kind];
    const put = (px: number, py: number, value: number, alpha: number): void => {
      if (px < 1 || py < 0 || px >= half - 1 || py >= half - 1) return; // a bare edge, so that one drawing never bleeds into the next
      const at = ((py + Math.round(oy * size)) * size + px + Math.round(ox * size)) * 4;
      if (alpha * 255 >= data[at + 3]!) data.set([Math.round(Math.max(0, Math.min(1, value)) * 255), 128, 128, Math.round(alpha * 255)], at);
    };
    if (kind !== 'blade') for (let y = 0; y < half * 0.92; y += 1) for (let w = -1; w <= 1; w += 1) put(Math.round(half * (0.5 + (kind === 'small' ? 0.03 * Math.sin((y / half) * 8.6) : 0))) + w, y, 0.15, 1);
    for (const l of leavesOf(kind)) {
      const [c, s] = [Math.cos(l.angle), Math.sin(l.angle)];
      const steps = Math.ceil(l.long * half * 1.5);
      const wide = Math.max(1, Math.ceil(l.wide * half * 1.5));
      for (let i = 0; i <= steps; i += 1) {
        const t = i / steps;
        const w = kind === 'blade' ? l.wide * (1 - t) ** 0.6 : l.wide * Math.sin(Math.PI * Math.min(1, t ** 0.72)) ** 0.85;
        const bend = kind === 'blade' ? 0.2 * t * t * (c < 0 ? -1 : 1) : 0;
        for (let k = -wide; k <= wide; k += 1) {
          const q = k / wide;
          const [u, v] = [t * l.long, q * w];
          const vein = kind === 'broad' ? 0.16 * (Math.abs(q) < 0.07 ? 1 : 0) + 0.07 * Math.max(0, Math.cos((t * 9 - Math.abs(q) * 1.8) * Math.PI * 2)) ** 6 : 0;
          put(Math.round((l.x + u * c - v * s + bend) * half), Math.round((l.y + u * s + v * c) * half), l.light + (q > 0 ? 0.09 : -0.07) + vein, 1);
        }
      }
    }
  }
  return data;
}

let shared: DataTexture | null = null;

export function sprigTexture(): DataTexture {
  if (shared) return shared;
  shared = new DataTexture(drawSprigs(), SPRIG_SIZE, SPRIG_SIZE, RGBAFormat, UnsignedByteType);
  shared.magFilter = LinearFilter;
  shared.minFilter = LinearMipmapLinearFilter;
  shared.generateMipmaps = true;
  shared.anisotropy = 4;
  shared.needsUpdate = true;
  return shared;
}
