// 18-music-forge task 12.1 (plan i47 § 10.5).
import { describe, expect, it } from 'vitest';
import type { Build } from '@/templates/generated';
import { cottage } from './cottage';
import type { ForgeField, Triple } from './field';
import { lighthouse } from './lighthouse';
import { meshCarved } from './mesh-carved';
import { musicBox } from './music-box';
import { buildPrintMesh, encodeStl, openEdges, PRINT_SIZE_MM, type TriMesh } from './print';
import { townhouse } from './townhouse';

/** A baked sphere inside the block (same construction as `field.test.ts`). */
function sphereField(): ForgeField {
  const N = 24;
  const min: Triple = [-0.5, -0.1, -0.5];
  const max: Triple = [0.5, 0.9, 0.5];
  const dMax = 0.4;
  const data = new Uint8Array(N * N * N * 4);
  const q = (v: number) => Math.round(Math.min(Math.max((v / dMax) * 0.5 + 0.5, 0), 1) * 255);
  for (let z = 0; z < N; z++)
    for (let y = 0; y < N; y++)
      for (let x = 0; x < N; x++) {
        const p = [x, y, z].map((v, a) => min[a]! + ((v + 0.5) / N) * (max[a]! - min[a]!));
        const d = Math.hypot(p[0]!, p[1]! - 0.4, p[2]!) - 0.3;
        data.set([q(d), q(d - 0.05), Math.round((1 - y / (N - 1)) * 255), 255], ((z * N + y) * N + x) * 4);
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
      regions: [{ c: [0, 0.7, 0], n: [0, 1, 0], tau: 0 }],
    },
  } as ForgeField;
}

interface Facet {
  n: number[];
  v: number[][];
}

function readStl(buffer: ArrayBuffer): Facet[] {
  const view = new DataView(buffer);
  const count = view.getUint32(80, true);
  expect(buffer.byteLength).toBe(84 + count * 50);
  const out: Facet[] = [];
  for (let t = 0; t < count; t++) {
    const o = 84 + t * 50;
    const f = (k: number) => view.getFloat32(o + k * 4, true);
    out.push({ n: [f(0), f(1), f(2)], v: [[f(3), f(4), f(5)], [f(6), f(7), f(8)], [f(9), f(10), f(11)]] });
  }
  return out;
}

function extent(facets: Facet[]): { min: number[]; max: number[] } {
  const min = [Infinity, Infinity, Infinity];
  const max = [-Infinity, -Infinity, -Infinity];
  for (const f of facets) for (const v of f.v) for (let a = 0; a < 3; a++) {
    min[a] = Math.min(min[a]!, v[a]!);
    max[a] = Math.max(max[a]!, v[a]!);
  }
  return { min, max };
}

const tallBox: Build = {
  parts: [{ primitive: 'box', position: { x: 5, y: 2, z: 0 }, size: { x: 1, y: 4, z: 2 }, rotationX: 0, rotationY: 0 }],
} as unknown as Build;

describe('print export (STL)', () => {
  it('writes a binary STL in millimetres, Z up, centred, base on the bed', () => {
    const facets = readStl(encodeStl([buildPrintMesh(tallBox)], { sizeMm: 120, fit: 'height' }));
    expect(facets).toHaveLength(12);
    const { min, max } = extent(facets);
    expect(min[2]).toBeCloseTo(0, 4);
    expect(max[2]).toBeCloseTo(120, 3); // the forge's y (4 high) is the printer's z
    expect(max[0]! - min[0]!).toBeCloseTo(30, 3); // x 1 → 30 mm
    expect(max[1]! - min[1]!).toBeCloseTo(60, 3); // forge z 2 → printer y 60 mm
    expect((min[0]! + max[0]!) / 2).toBeCloseTo(0, 4);
    expect((min[1]! + max[1]!) / 2).toBeCloseTo(0, 4);
  });

  it('points every facet normal outward', () => {
    const facets = readStl(encodeStl([buildPrintMesh(tallBox)], { sizeMm: 100, fit: 'width' }));
    const { min, max } = extent(facets);
    const centre = [0, 1, 2].map((a) => (min[a]! + max[a]!) / 2);
    for (const f of facets) {
      const mid = [0, 1, 2].map((a) => (f.v[0]![a]! + f.v[1]![a]! + f.v[2]![a]!) / 3);
      const out = mid.reduce((s, m, a) => s + (m - centre[a]!) * f.n[a]!, 0);
      expect(out).toBeGreaterThan(0);
    }
  });

  it('fits the widest horizontal side for houses and machines', () => {
    const { min, max } = extent(readStl(encodeStl([buildPrintMesh(cottage())], { sizeMm: PRINT_SIZE_MM.build, fit: 'width' })));
    expect(Math.max(max[0]! - min[0]!, max[1]! - min[1]!)).toBeCloseTo(150, 2);
  });

  it('carves a watertight figurine (surface nets at full resolution)', () => {
    const net = meshCarved(sphereField(), 1, 1, 1);
    const mesh: TriMesh = { positions: net.positions, indices: net.indices };
    expect(net.indices.length).toBeGreaterThan(300);
    expect(openEdges(mesh)).toBe(0);
  });

  it('makes every build object of closed part shells', () => {
    for (const make of [cottage, lighthouse, townhouse, musicBox]) {
      const build = make();
      const mesh = buildPrintMesh(build);
      expect(openEdges(mesh), build.id).toBe(0);
      const cylinders = build.parts.filter((p) => p.primitive === 'cylinder').length;
      expect(mesh.positions.length / 9).toBe(cylinders * 64 + (build.parts.length - cylinders) * 12);
    }
  });

  it('finds the rim of a hole', () => {
    const box = buildPrintMesh(tallBox);
    expect(openEdges({ positions: box.positions.slice(0, box.positions.length - 18), indices: null })).toBe(4);
  });

  it('writes an empty but valid file for no triangles', () => {
    expect(readStl(encodeStl([], { sizeMm: 100, fit: 'height' }))).toHaveLength(0);
  });
});
