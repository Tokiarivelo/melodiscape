/**
 * One picture of four twigs, drawn by numbers when it is first asked for (no file): red = light on each leaf and its veins,
 * alpha = where there is a leaf. A crown is made of cards that each show one twig, so a tree has tens of thousands of leaves
 * for a few thousand triangles. Quarters (u, v from the bottom left): broad leaves, small leaves; needles, blades of grass.
 */
import { DataTexture, LinearFilter, LinearMipmapLinearFilter, RGBAFormat, UnsignedByteType } from 'three';

export const SPRIG_SIZE = 1024;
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

/** Gaps between the leaves matter as much as the leaves: a full card reads as one big leaf. */
const SPRAY = { broad: [3, 0.4, 3, 0.155, 0.044], small: [4, 0.4, 4, 0.105, 0.022], needle: [6, 0.44, 13, 0.066, 0.0042] } as const;

/** The side twigs of a spray, left and right in turn, and the stem's own end. */
function twigsOf(count: number, long: number): { x: number; y: number; angle: number; long: number }[] {
  const out = [{ x: 0.5, y: 0.5, angle: Math.PI / 2, long: 0.4 }];
  for (let i = 0; i < count * 2; i += 1) {
    const t = i / (count * 2);
    const side = i % 2 ? 1 : -1;
    out.push({ x: 0.5, y: 0.06 + t * 0.66, angle: Math.PI / 2 - side * (1.0 - 0.3 * t + 0.16 * (rand(i + 21) - 0.5)), long: long * (1 - 0.55 * Math.abs(t - 0.25)) * (0.85 + 0.3 * rand(i + 60)) });
  }
  return out;
}

function leavesOf(kind: keyof typeof SPRIGS): Leaf[] {
  const out: Leaf[] = [];
  const add = (x: number, y: number, angle: number, long: number, wide: number): void => void out.push({ x, y, angle, long, wide, light: 0.2 + 0.75 * rand(out.length + 3) });
  if (kind !== 'blade') {
    // A stem with side twigs, each with its leaves: [side twigs, their length, leaves on each side of a twig, leaf length, leaf width].
    const [twigs, long, leaves, l, w] = SPRAY[kind];
    for (const twig of twigsOf(twigs, long)) {
      for (let i = 0; i < leaves; i += 1) {
        const t = (i + 0.7) / (leaves + 0.2);
        for (const side of [-1, 1]) {
          const n = out.length;
          add(twig.x + Math.cos(twig.angle) * twig.long * t, twig.y + Math.sin(twig.angle) * twig.long * t, twig.angle + side * (kind === 'needle' ? 0.85 : 0.75 + 0.4 * rand(n + 7)), l * (0.75 + 0.45 * rand(n + 90)) * (1 - 0.25 * t), w * (0.85 + 0.3 * rand(n + 50)));
        }
      }
      add(twig.x + Math.cos(twig.angle) * twig.long * 0.95, twig.y + Math.sin(twig.angle) * twig.long * 0.95, twig.angle, l * 0.9, w * 0.9);
    }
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
    if (kind !== 'blade') {
      const wood = [{ x: 0.5, y: 0, angle: Math.PI / 2, long: 0.86 }, ...twigsOf(SPRAY[kind][0], SPRAY[kind][1])];
      const thick = Math.max(1, Math.round(size / 512));
      wood.forEach((w, n) => {
        for (let t = 0; t <= w.long * half; t += 0.6) for (let k = 0; k <= (n ? thick - 1 : thick); k += 1) put(Math.round(w.x * half + Math.cos(w.angle) * t) + k, Math.round(w.y * half + Math.sin(w.angle) * t), 0.15, 1);
      });
    }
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
          const vein = kind === 'broad' ? 0.16 * (Math.abs(q) < 0.1 ? 1 : 0) + 0.07 * Math.max(0, Math.cos((t * 9 - Math.abs(q) * 1.8) * Math.PI * 2)) ** 6 : 0;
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
