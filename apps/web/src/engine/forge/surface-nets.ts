/**
 * Surface nets: one vertex per grid cell crossed by the surface, one quad per crossed grid edge (low tier mesher of
 * the forge, decision 008). Pure, no Three.js: the worker returns plain typed arrays.
 */

export interface GridSpec {
  readonly origin: readonly [number, number, number];
  readonly step: readonly [number, number, number];
  /** Number of samples on each axis (cells = samples − 1). */
  readonly dims: readonly [number, number, number];
}

export interface NetMesh {
  readonly positions: Float32Array;
  readonly normals: Float32Array;
  readonly indices: Uint32Array;
}

export type DistanceFn = (x: number, y: number, z: number) => number;

const CORNERS: readonly (readonly [number, number, number])[] = [
  [0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1], [0, 1, 1], [1, 1, 1],
];
const EDGES: readonly (readonly [number, number])[] = [
  [0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7],
];

export function sampleGrid(grid: GridSpec, f: DistanceFn): Float32Array {
  const [nx, ny, nz] = grid.dims;
  const out = new Float32Array(nx * ny * nz);
  let i = 0;
  for (let z = 0; z < nz; z++) {
    for (let y = 0; y < ny; y++) {
      for (let x = 0; x < nx; x++) {
        out[i++] = f(grid.origin[0] + x * grid.step[0], grid.origin[1] + y * grid.step[1], grid.origin[2] + z * grid.step[2]);
      }
    }
  }
  return out;
}

/** Meshes the zero level of sampled values (negative inside). Faces wind counter-clockwise seen from outside. */
export function surfaceNets(grid: GridSpec, values: Float32Array): NetMesh {
  const [nx, ny, nz] = grid.dims;
  const cx = nx - 1;
  const cy = ny - 1;
  const cellVertex = new Int32Array(cx * cy * (nz - 1)).fill(-1);
  const pos: number[] = [];
  const nor: number[] = [];
  const at = (x: number, y: number, z: number): number => values[(z * ny + y) * nx + x]!;
  const corner = new Float64Array(8);

  for (let z = 0; z < nz - 1; z++) {
    for (let y = 0; y < cy; y++) {
      for (let x = 0; x < cx; x++) {
        let mask = 0;
        for (let k = 0; k < 8; k++) {
          const [dx, dy, dz] = CORNERS[k]!;
          corner[k] = at(x + dx, y + dy, z + dz);
          if (corner[k]! < 0) mask |= 1 << k;
        }
        if (mask === 0 || mask === 255) continue;
        let sx = 0;
        let sy = 0;
        let sz = 0;
        let count = 0;
        for (const [a, b] of EDGES) {
          const va = corner[a]!;
          const vb = corner[b]!;
          if (va < 0 === vb < 0) continue;
          const t = va / (va - vb);
          const ca = CORNERS[a]!;
          const cb = CORNERS[b]!;
          sx += ca[0] + t * (cb[0] - ca[0]);
          sy += ca[1] + t * (cb[1] - ca[1]);
          sz += ca[2] + t * (cb[2] - ca[2]);
          count++;
        }
        cellVertex[(z * cy + y) * cx + x] = pos.length / 3;
        pos.push(
          grid.origin[0] + (x + sx / count) * grid.step[0],
          grid.origin[1] + (y + sy / count) * grid.step[1],
          grid.origin[2] + (z + sz / count) * grid.step[2],
        );
        const gx = corner[1]! - corner[0]! + corner[3]! - corner[2]! + corner[5]! - corner[4]! + corner[7]! - corner[6]!;
        const gy = corner[2]! - corner[0]! + corner[3]! - corner[1]! + corner[6]! - corner[4]! + corner[7]! - corner[5]!;
        const gz = corner[4]! - corner[0]! + corner[5]! - corner[1]! + corner[6]! - corner[2]! + corner[7]! - corner[3]!;
        const lx = gx / grid.step[0];
        const ly = gy / grid.step[1];
        const lz = gz / grid.step[2];
        const len = Math.hypot(lx, ly, lz) || 1;
        nor.push(lx / len, ly / len, lz / len);
      }
    }
  }

  const idx: number[] = [];
  const cell = (x: number, y: number, z: number): number => cellVertex[(z * cy + y) * cx + x]!;
  const quad = (a: number, b: number, c: number, d: number, flip: boolean): void => {
    if (a < 0 || b < 0 || c < 0 || d < 0) return;
    if (flip) idx.push(a, c, b, a, d, c);
    else idx.push(a, b, c, a, c, d);
  };
  // An edge along an axis from sample (x, y, z) is shared by the four cells round it.
  for (let z = 1; z < nz - 1; z++) {
    for (let y = 1; y < ny - 1; y++) {
      for (let x = 0; x < cx; x++) {
        const inside = at(x, y, z) < 0;
        if (inside === at(x + 1, y, z) < 0) continue;
        quad(cell(x, y - 1, z - 1), cell(x, y, z - 1), cell(x, y, z), cell(x, y - 1, z), !inside);
      }
    }
  }
  for (let z = 1; z < nz - 1; z++) {
    for (let y = 0; y < cy; y++) {
      for (let x = 1; x < nx - 1; x++) {
        const inside = at(x, y, z) < 0;
        if (inside === at(x, y + 1, z) < 0) continue;
        quad(cell(x - 1, y, z - 1), cell(x - 1, y, z), cell(x, y, z), cell(x, y, z - 1), !inside);
      }
    }
  }
  for (let z = 0; z < nz - 1; z++) {
    for (let y = 1; y < ny - 1; y++) {
      for (let x = 1; x < nx - 1; x++) {
        const inside = at(x, y, z) < 0;
        if (inside === at(x, y, z + 1) < 0) continue;
        quad(cell(x - 1, y - 1, z), cell(x, y - 1, z), cell(x, y, z), cell(x - 1, y, z), !inside);
      }
    }
  }
  return { positions: new Float32Array(pos), normals: new Float32Array(nor), indices: new Uint32Array(idx) };
}
