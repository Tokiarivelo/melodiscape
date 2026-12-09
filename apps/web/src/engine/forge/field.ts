/**
 * The carved field of a sculpt object (spec 18, decision 008), evaluated on the CPU: the same formula as the
 * ray-march shader (`xr/forge/sculpt-material.ts`), used by the low tier mesher and by tests.
 *
 * `D(x) = max(block(x), c(x) − R · (1 − s(rough)), d(x) − R · (1 − s(fine)))`, `s(p) = smoothstep((p − τ) / w)`.
 */

export type Triple = readonly [number, number, number];

export interface ForgeRegion {
  /** Centroid and mean normal of a surface region, model units. */
  readonly c: Triple;
  readonly n: Triple;
  /** Carve order, 0 first. */
  readonly tau: number;
}

/** `field.json` written by `apps/api/scripts/bake_forge_field.py`. */
export interface ForgeFieldMeta {
  readonly schema: 'music-world.forge-field.v1';
  readonly size: Triple;
  readonly bounds: { readonly min: Triple; readonly max: Triple };
  readonly block: { readonly min: Triple; readonly max: Triple };
  readonly dMax: number;
  readonly carveRadius: number;
  readonly regions: readonly ForgeRegion[];
}

export interface ForgeField {
  readonly meta: ForgeFieldMeta;
  /** RGBA8 texels, x fastest (`field.bin`). */
  readonly data: Uint8Array;
}

/** Width of the cut front in carve order: a region is cut over this share of its pass. */
export const CARVE_SOFTNESS = 0.08;

/** Pass progress 0–1 → the front position, so that τ = 1 is fully cut at progress 1. */
export function frontOf(progress: number): number {
  return progress * (1 + CARVE_SOFTNESS);
}

export function smoothstep01(x: number): number {
  const c = Math.min(Math.max(x, 0), 1);
  return c * c * (3 - 2 * c);
}

/** Signed distance to an axis-aligned box. */
export function boxDistance(min: Triple, max: Triple, x: number, y: number, z: number): number {
  const qx = Math.abs(x - (min[0] + max[0]) / 2) - (max[0] - min[0]) / 2;
  const qy = Math.abs(y - (min[1] + max[1]) / 2) - (max[1] - min[1]) / 2;
  const qz = Math.abs(z - (min[2] + max[2]) / 2) - (max[2] - min[2]) / 2;
  const outside = Math.hypot(Math.max(qx, 0), Math.max(qy, 0), Math.max(qz, 0));
  return outside + Math.min(Math.max(qx, qy, qz), 0);
}

/** The three channels at a point, trilinear, model units: `[d, c, τ]`. Outside the volume: clamped to its edge. */
export function sampleField(field: ForgeField, x: number, y: number, z: number, out: number[] = [0, 0, 0]): number[] {
  const { size, bounds, dMax } = field.meta;
  const [nx, ny, nz] = size;
  const fx = Math.min(Math.max(((x - bounds.min[0]) / (bounds.max[0] - bounds.min[0])) * nx - 0.5, 0), nx - 1);
  const fy = Math.min(Math.max(((y - bounds.min[1]) / (bounds.max[1] - bounds.min[1])) * ny - 0.5, 0), ny - 1);
  const fz = Math.min(Math.max(((z - bounds.min[2]) / (bounds.max[2] - bounds.min[2])) * nz - 0.5, 0), nz - 1);
  const x0 = Math.min(Math.floor(fx), nx - 2);
  const y0 = Math.min(Math.floor(fy), ny - 2);
  const z0 = Math.min(Math.floor(fz), nz - 2);
  const tx = fx - x0;
  const ty = fy - y0;
  const tz = fz - z0;
  const data = field.data;
  for (let ch = 0; ch < 3; ch++) {
    let acc = 0;
    for (let k = 0; k < 8; k++) {
      const dx = k & 1;
      const dy = (k >> 1) & 1;
      const dz = (k >> 2) & 1;
      const w = (dx ? tx : 1 - tx) * (dy ? ty : 1 - ty) * (dz ? tz : 1 - tz);
      acc += w * data[(((z0 + dz) * ny + (y0 + dy)) * nx + (x0 + dx)) * 4 + ch]!;
    }
    out[ch] = ch < 2 ? (acc / 255 - 0.5) * 2 * dMax : acc / 255;
  }
  return out;
}

/** Carved surface distance at a point for the given pass progress values (0–1). */
export function carvedDistance(field: ForgeField, x: number, y: number, z: number, rough: number, fine: number): number {
  const { block, carveRadius } = field.meta;
  const [d, c, tau] = sampleField(field, x, y, z, scratch);
  const sRough = smoothstep01((frontOf(rough) - tau!) / CARVE_SOFTNESS);
  const sFine = smoothstep01((frontOf(fine) - tau!) / CARVE_SOFTNESS);
  return Math.max(
    boxDistance(block.min, block.max, x, y, z),
    c! - carveRadius * (1 - sRough),
    d! - carveRadius * (1 - sFine),
  );
}
const scratch = [0, 0, 0];

/** Regions whose cut front crossed between two progress values of a pass (chips of a step, requirement 2.4). */
export function regionsCutBetween(meta: ForgeFieldMeta, from: number, to: number): ForgeRegion[] {
  const a = frontOf(from) - CARVE_SOFTNESS / 2;
  const b = frontOf(to) - CARVE_SOFTNESS / 2;
  return meta.regions.filter((r) => r.tau > a && r.tau <= b);
}

/** First point of the carved surface met going out from a region along its normal (where the chisel touches). */
export function surfaceAlong(
  field: ForgeField,
  c: Triple,
  n: Triple,
  rough: number,
  fine: number,
): [number, number, number] {
  const { bounds, size } = field.meta;
  const step = (bounds.max[0] - bounds.min[0]) / size[0];
  for (let i = 0; i < 160; i++) {
    const x = c[0] + n[0] * step * i;
    const y = c[1] + n[1] * step * i;
    const z = c[2] + n[2] * step * i;
    if (carvedDistance(field, x, y, z, rough, fine) >= 0) return [x, y, z];
  }
  return [c[0], c[1], c[2]];
}
