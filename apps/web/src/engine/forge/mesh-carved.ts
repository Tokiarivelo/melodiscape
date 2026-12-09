/**
 * Mesh of the carved block at given pass progress values (tier `low`, spec 18 task 1.5). Pure.
 *
 * Samples the baked lattice itself (every `stride`-th voxel centre): one texel read per sample, no interpolation, so a
 * remesh fits the 8 ms budget of requirement 5.1. Same formula as `carvedDistance` at those points.
 */
import { CARVE_SOFTNESS, frontOf, type ForgeField } from './field';
import { surfaceNets, type GridSpec, type NetMesh } from './surface-nets';

/** Low tier: every second voxel of the baked volume. */
export const LOW_TIER_STRIDE = 2;

export function carvedLattice(
  field: ForgeField,
  rough: number,
  fine: number,
  stride = LOW_TIER_STRIDE,
): { grid: GridSpec; values: Float32Array } {
  const { size, bounds, block, dMax, carveRadius } = field.meta;
  const [nx, ny, nz] = size;
  const vx = (bounds.max[0] - bounds.min[0]) / nx;
  const vy = (bounds.max[1] - bounds.min[1]) / ny;
  const vz = (bounds.max[2] - bounds.min[2]) / nz;
  const dims: [number, number, number] = [Math.ceil(nx / stride), Math.ceil(ny / stride), Math.ceil(nz / stride)];
  const origin: [number, number, number] = [bounds.min[0] + vx / 2, bounds.min[1] + vy / 2, bounds.min[2] + vz / 2];
  const values = new Float32Array(dims[0] * dims[1] * dims[2]);
  const cx = (block.min[0] + block.max[0]) / 2;
  const cy = (block.min[1] + block.max[1]) / 2;
  const cz = (block.min[2] + block.max[2]) / 2;
  const hx = (block.max[0] - block.min[0]) / 2;
  const hy = (block.max[1] - block.min[1]) / 2;
  const hz = (block.max[2] - block.min[2]) / 2;
  const fr = frontOf(rough);
  const ff = frontOf(fine);
  const scale = (2 * dMax) / 255;
  const data = field.data;
  let i = 0;
  for (let k = 0; k < dims[2]; k++) {
    const z = origin[2] + k * stride * vz;
    const qz = Math.abs(z - cz) - hz;
    for (let j = 0; j < dims[1]; j++) {
      const y = origin[1] + j * stride * vy;
      const qy = Math.abs(y - cy) - hy;
      const row = ((k * stride) * ny + j * stride) * nx;
      for (let m = 0; m < dims[0]; m++) {
        const x = origin[0] + m * stride * vx;
        const qx = Math.abs(x - cx) - hx;
        const ox = qx > 0 ? qx : 0;
        const oy = qy > 0 ? qy : 0;
        const oz = qz > 0 ? qz : 0;
        const inner = Math.max(qx, qy, qz);
        const box = Math.sqrt(ox * ox + oy * oy + oz * oz) + (inner < 0 ? inner : 0);
        const t = (row + m * stride) * 4;
        const d = data[t]! * scale - dMax;
        const c = data[t + 1]! * scale - dMax;
        const tau = data[t + 2]! / 255;
        let a = (fr - tau) / CARVE_SOFTNESS;
        a = a < 0 ? 0 : a > 1 ? 1 : a;
        let b = (ff - tau) / CARVE_SOFTNESS;
        b = b < 0 ? 0 : b > 1 ? 1 : b;
        const sR = a * a * (3 - 2 * a);
        const sF = b * b * (3 - 2 * b);
        values[i++] = Math.max(box, c - carveRadius * (1 - sR), d - carveRadius * (1 - sF));
      }
    }
  }
  return { grid: { origin, step: [stride * vx, stride * vy, stride * vz], dims }, values };
}

export function meshCarved(field: ForgeField, rough: number, fine: number, stride = LOW_TIER_STRIDE): NetMesh {
  const { grid, values } = carvedLattice(field, rough, fine, stride);
  return surfaceNets(grid, values);
}
