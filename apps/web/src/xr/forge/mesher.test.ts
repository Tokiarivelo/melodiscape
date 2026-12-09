// 18-music-forge task 1.5 (requirements 2.6, 5.1).
import { describe, expect, it, vi } from 'vitest';
import { meshCarved } from '../../engine/forge/mesh-carved';
import type { ForgeField } from '../../engine/forge/field';
import { MAX_REMESH_PER_SEC, createMesher } from './mesher';

const N = 8;
const field: ForgeField = {
  data: new Uint8Array(N * N * N * 4).fill(255),
  meta: {
    schema: 'music-world.forge-field.v1',
    size: [N, N, N],
    bounds: { min: [-1, -0.2, -1], max: [1, 1.8, 1] },
    block: { min: [-0.5, 0, -0.5], max: [0.5, 1, 0.5] },
    dMax: 0.5,
    carveRadius: 1,
    regions: [],
  },
};

describe('low tier mesher (req 2.6, 5.1)', () => {
  it('meshes the raw block as a closed box', () => {
    const mesh = meshCarved(field, 0, 0, 1);
    expect(mesh.indices.length).toBeGreaterThan(0);
    for (let i = 1; i < mesh.positions.length; i += 3) {
      expect(mesh.positions[i]!).toBeGreaterThanOrEqual(-0.05);
      expect(mesh.positions[i]!).toBeLessThanOrEqual(1.05);
    }
  });

  it('remeshes at most 10 times a second and skips unchanged progress', () => {
    vi.stubGlobal('Worker', undefined);
    const onMesh = vi.fn();
    const mesher = createMesher(field, onMesh, 1);
    mesher.request(0.1, 0, 0);
    mesher.request(0.2, 0, 10); // too soon
    mesher.request(0.2, 0, 1000 / MAX_REMESH_PER_SEC);
    mesher.request(0.2, 0, 500); // unchanged
    expect(onMesh).toHaveBeenCalledTimes(2);
    mesher.dispose();
    vi.unstubAllGlobals();
  });
});
