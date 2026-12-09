// 18-music-forge task 1.3 (requirements 2.2, 2.3, 2.6).
import { describe, expect, it } from 'vitest';
import { boxDistance, carvedDistance, regionsCutBetween, sampleField, type ForgeField, type Triple } from './field';
import { sampleGrid, surfaceNets, type GridSpec } from './surface-nets';

const R = 0.3;
const C: Triple = [0, 0.4, 0];
const N = 24;

/** A sphere baked like `bake_forge_field.py` would: d exact, c = d − 0.05, τ by height (top first). */
function sphereField(): ForgeField {
  const min: Triple = [-0.5, -0.1, -0.5];
  const max: Triple = [0.5, 0.9, 0.5];
  const dMax = 0.4;
  const data = new Uint8Array(N * N * N * 4);
  const q = (v: number) => Math.round(Math.min(Math.max((v / dMax) * 0.5 + 0.5, 0), 1) * 255);
  for (let z = 0; z < N; z++)
    for (let y = 0; y < N; y++)
      for (let x = 0; x < N; x++) {
        const px = min[0] + ((x + 0.5) / N) * (max[0] - min[0]);
        const py = min[1] + ((y + 0.5) / N) * (max[1] - min[1]);
        const pz = min[2] + ((z + 0.5) / N) * (max[2] - min[2]);
        const d = Math.hypot(px - C[0], py - C[1], pz - C[2]) - R;
        const i = ((z * N + y) * N + x) * 4;
        data.set([q(d), q(d - 0.05), Math.round((1 - y / (N - 1)) * 255), 255], i);
      }
  return {
    data,
    meta: {
      schema: 'music-world.forge-field.v1',
      size: [N, N, N],
      bounds: { min, max },
      block: { min: [-0.35, 0.05, -0.35], max: [0.35, 0.75, 0.35] },
      dMax,
      carveRadius: dMax + 0.35,
      regions: [
        { c: [0, 0.7, 0], n: [0, 1, 0], tau: 0 },
        { c: [0.3, 0.4, 0], n: [1, 0, 0], tau: 0.5 },
        { c: [0, 0.1, 0], n: [0, -1, 0], tau: 1 },
      ],
    },
  };
}

describe('carved field (req 2.2, 2.3)', () => {
  const field = sphereField();
  const { block } = field.meta;

  it('is the raw block before any cut, its flat faces untouched', () => {
    const points: Triple[] = [[0, 0.4, 0.34], [0.34, 0.74, 0.34], [0.1, 0.2, -0.3]];
    for (const [x, y, z] of points) {
      expect(carvedDistance(field, x, y, z, 0, 0)).toBeCloseTo(boxDistance(block.min, block.max, x, y, z), 6);
    }
  });

  it('is the final surface once both passes are done', () => {
    const [d] = sampleField(field, 0.25, 0.4, 0);
    expect(carvedDistance(field, 0.25, 0.4, 0, 1, 1)).toBeCloseTo(d!, 6);
    expect(Math.abs(carvedDistance(field, C[0] + R, C[1], C[2], 1, 1))).toBeLessThan(0.03);
  });

  it('only removes matter as the passes advance', () => {
    const p = [0.3, 0.65, 0.2] as const;
    let prev = -Infinity;
    for (let k = 0; k <= 10; k++) {
      const v = carvedDistance(field, ...p, k / 10, Math.max(0, (k - 5) / 5));
      expect(v).toBeGreaterThanOrEqual(prev - 1e-9);
      prev = v;
    }
  });

  it('cuts the top first (carve order)', () => {
    const top = carvedDistance(field, 0.3, 0.74, 0.3, 0.3, 0);
    const bottom = carvedDistance(field, 0.3, 0.06, 0.3, 0.3, 0);
    expect(top).toBeGreaterThan(0);
    expect(bottom).toBeLessThanOrEqual(0);
  });

  it('names the regions cut by a step', () => {
    expect(regionsCutBetween(field.meta, 0, 0.1).map((r) => r.tau)).toEqual([0]);
    expect(regionsCutBetween(field.meta, 0.1, 1).map((r) => r.tau)).toEqual([0.5, 1]);
  });
});

describe('surface nets (req 2.6)', () => {
  const grid: GridSpec = { origin: [-0.5, -0.1, -0.5], step: [1 / 31, 1 / 31, 1 / 31], dims: [32, 32, 32] };
  const sphere = (x: number, y: number, z: number) => Math.hypot(x - C[0], y - C[1], z - C[2]) - R;
  const mesh = surfaceNets(grid, sampleGrid(grid, sphere));

  it('puts the vertices on the surface', () => {
    expect(mesh.positions.length).toBeGreaterThan(300);
    for (let i = 0; i < mesh.positions.length; i += 3) {
      expect(Math.abs(sphere(mesh.positions[i]!, mesh.positions[i + 1]!, mesh.positions[i + 2]!))).toBeLessThan(0.01);
    }
  });

  it('is closed and wound outwards, normals outwards', () => {
    const edges = new Map<string, number>();
    const p = mesh.positions;
    let outward = 0;
    for (let t = 0; t < mesh.indices.length; t += 3) {
      const [a, b, c] = [mesh.indices[t]!, mesh.indices[t + 1]!, mesh.indices[t + 2]!];
      for (const [u, v] of [[a, b], [b, c], [c, a]] as const) {
        const key = u < v ? `${u}_${v}` : `${v}_${u}`;
        edges.set(key, (edges.get(key) ?? 0) + 1);
      }
      const e1 = [p[b * 3]! - p[a * 3]!, p[b * 3 + 1]! - p[a * 3 + 1]!, p[b * 3 + 2]! - p[a * 3 + 2]!];
      const e2 = [p[c * 3]! - p[a * 3]!, p[c * 3 + 1]! - p[a * 3 + 1]!, p[c * 3 + 2]! - p[a * 3 + 2]!];
      const n = [e1[1]! * e2[2]! - e1[2]! * e2[1]!, e1[2]! * e2[0]! - e1[0]! * e2[2]!, e1[0]! * e2[1]! - e1[1]! * e2[0]!];
      const r = [p[a * 3]! - C[0], p[a * 3 + 1]! - C[1], p[a * 3 + 2]! - C[2]];
      if (n[0]! * r[0]! + n[1]! * r[1]! + n[2]! * r[2]! > 0) outward++;
    }
    expect([...edges.values()].every((n) => n === 2)).toBe(true);
    expect(outward).toBe(mesh.indices.length / 3);
    for (let i = 0; i < mesh.normals.length; i += 3) {
      const r = [p[i]! - C[0], p[i + 1]! - C[1], p[i + 2]! - C[2]];
      expect(mesh.normals[i]! * r[0]! + mesh.normals[i + 1]! * r[1]! + mesh.normals[i + 2]! * r[2]!).toBeGreaterThan(0);
    }
  });
});

describe('low tier lattice (req 2.6)', () => {
  it('equals the carved distance at the voxel centres it samples', async () => {
    const { carvedLattice } = await import('./mesh-carved');
    const field = sphereField();
    const { grid, values } = carvedLattice(field, 0.4, 0.2, 2);
    for (const [m, j, k] of [[3, 5, 2], [6, 6, 6], [10, 1, 4]] as const) {
      const x = grid.origin[0] + m * grid.step[0];
      const y = grid.origin[1] + j * grid.step[1];
      const z = grid.origin[2] + k * grid.step[2];
      const v = values[(k * grid.dims[1] + j) * grid.dims[0] + m]!;
      expect(v).toBeCloseTo(carvedDistance(field, x, y, z, 0.4, 0.2), 5);
    }
  });
});
