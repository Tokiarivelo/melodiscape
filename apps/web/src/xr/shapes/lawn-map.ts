/**
 * Where the grass of a town is, seen from above: one picture of the ground, in which every point says its colour and the
 * height of the lawn there (alpha 0: a street, water, sand). Read by the blades that stand round a walker (`grass.ts`). Pure.
 */
import type { BufferGeometry } from 'three';

/** Highest lawn the picture can hold, plate units (`city-geometry.ts` puts its yards at 0.015). */
export const LAWN_TOP = 0.03;

const step = (a: number, b: number, x: number): number => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
/** How much a flat ground colour (linear) is grass: the rule of `ground-glsl.ts`. */
export const grassShare = (r: number, g: number, b: number): number => step(1.06, 1.22, g / Math.max(r, 1e-3)) * step(1.06, 1.25, g / Math.max(b, 1e-3));

export interface LawnMap {
  /** `size` × `size` × 4 bytes: colour (square root of the linear value), then the height; row 0 is z = -half. */
  readonly data: Uint8Array;
  /** Share of the picture that is lawn. */
  readonly share: number;
}

/** Draws the flat faces of `parts` from above on a square of side 2 × `half`; the highest wins. */
export function lawnMap(parts: readonly BufferGeometry[], half: number, size: number): LawnMap {
  const data = new Uint8Array(size * size * 4);
  const top = new Float32Array(size * size).fill(-Infinity);
  const k = size / (2 * half);
  for (const part of parts) {
    const at = part.getAttribute('position');
    const colour = part.getAttribute('color');
    if (!at || !colour) continue;
    const n = part.index ? part.index.count : at.count;
    for (let f = 0; f + 2 < n; f += 3) {
      const a = part.index ? part.index.getX(f) : f;
      const b = part.index ? part.index.getX(f + 1) : f + 1;
      const c = part.index ? part.index.getX(f + 2) : f + 2;
      const ax = (at.getX(a) + half) * k - 0.5;
      const az = (at.getZ(a) + half) * k - 0.5;
      const bx = (at.getX(b) + half) * k - 0.5;
      const bz = (at.getZ(b) + half) * k - 0.5;
      const cx = (at.getX(c) + half) * k - 0.5;
      const cz = (at.getZ(c) + half) * k - 0.5;
      const area = (bx - ax) * (cz - az) - (cx - ax) * (bz - az);
      if (Math.abs(area) < 1e-6) continue; // a kerb, seen from above
      const ya = at.getY(a);
      const yb = at.getY(b);
      const yc = at.getY(c);
      const r = (colour.getX(a) + colour.getX(b) + colour.getX(c)) / 3;
      const g = (colour.getY(a) + colour.getY(b) + colour.getY(c)) / 3;
      const l = (colour.getZ(a) + colour.getZ(b) + colour.getZ(c)) / 3;
      const green = grassShare(r, g, l) > 0.6;
      const paint = [r, g, l].map((v) => Math.round(255 * Math.sqrt(Math.min(1, Math.max(0, v)))));
      const z0 = Math.max(0, Math.ceil(Math.min(az, bz, cz)));
      const z1 = Math.min(size - 1, Math.floor(Math.max(az, bz, cz)));
      for (let z = z0; z <= z1; z += 1) {
        // the piece of this row inside the triangle: between the two sides it crosses
        let from = Infinity;
        let to = -Infinity;
        for (const [px, pz, qx, qz] of [[ax, az, bx, bz], [bx, bz, cx, cz], [cx, cz, ax, az]] as const) {
          if ((pz > z && qz > z) || (pz < z && qz < z)) continue;
          if (pz === qz) {
            from = Math.min(from, px, qx);
            to = Math.max(to, px, qx);
            continue;
          }
          const x = px + ((z - pz) / (qz - pz)) * (qx - px);
          from = Math.min(from, x);
          to = Math.max(to, x);
        }
        const x0 = Math.max(0, Math.ceil(from));
        const x1 = Math.min(size - 1, Math.floor(to));
        for (let x = x0; x <= x1; x += 1) {
          const wb = ((x - ax) * (cz - az) - (cx - ax) * (z - az)) / area;
          const wc = ((bx - ax) * (z - az) - (x - ax) * (bz - az)) / area;
          const y = ya + wb * (yb - ya) + wc * (yc - ya);
          const i = z * size + x;
          if (y < top[i]!) continue;
          top[i] = y;
          data[i * 4] = paint[0]!;
          data[i * 4 + 1] = paint[1]!;
          data[i * 4 + 2] = paint[2]!;
          data[i * 4 + 3] = green && y >= 0 && y <= LAWN_TOP ? 1 + Math.round((254 * y) / LAWN_TOP) : 0;
        }
      }
    }
  }
  let lawn = 0;
  for (let i = 3; i < data.length; i += 4) if (data[i]! > 0) lawn += 1;
  return { data, share: lawn / (size * size) };
}
