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

/** Growable typed buffer: no boxed arrays in the meshing loops. */
class FloatBuf {
  data = new Float32Array(4096);
  length = 0;
  push3(a: number, b: number, c: number): void {
    if (this.length + 3 > this.data.length) {
      const next = new Float32Array(this.data.length * 2);
      next.set(this.data);
      this.data = next;
    }
    this.data[this.length++] = a;
    this.data[this.length++] = b;
    this.data[this.length++] = c;
  }
}

class IndexBuf {
  data = new Uint32Array(8192);
  length = 0;
  push6(a: number, b: number, c: number, d: number, e: number, f: number): void {
    if (this.length + 6 > this.data.length) {
      const next = new Uint32Array(this.data.length * 2);
      next.set(this.data);
      this.data = next;
    }
    const o = this.length;
    this.data[o] = a;
    this.data[o + 1] = b;
    this.data[o + 2] = c;
    this.data[o + 3] = d;
    this.data[o + 4] = e;
    this.data[o + 5] = f;
    this.length = o + 6;
  }
}

const EDGE_A = new Int8Array(EDGES.map((e) => e[0]));
const EDGE_B = new Int8Array(EDGES.map((e) => e[1]));
const CX = new Int8Array(CORNERS.map((c) => c[0]));
const CY = new Int8Array(CORNERS.map((c) => c[1]));
const CZ = new Int8Array(CORNERS.map((c) => c[2]));

/** Meshes the zero level of sampled values (negative inside). Faces wind counter-clockwise seen from outside. */
export function surfaceNets(grid: GridSpec, values: Float32Array): NetMesh {
  const [nx, ny, nz] = grid.dims;
  const [ox, oy, oz] = grid.origin;
  const [stx, sty, stz] = grid.step;
  const cx = nx - 1;
  const cy = ny - 1;
  const sxy = nx * ny;
  const cellVertex = new Int32Array(cx * cy * (nz - 1)).fill(-1);
  const pos = new FloatBuf();
  const nor = new FloatBuf();
  const corner = new Float64Array(8);
  const offs = CORNERS.map(([dx, dy, dz]) => dz * sxy + dy * nx + dx);

  for (let z = 0; z < nz - 1; z++) {
    for (let y = 0; y < cy; y++) {
      for (let x = 0; x < cx; x++) {
        const base = z * sxy + y * nx + x;
        let mask = 0;
        for (let k = 0; k < 8; k++) {
          const v = values[base + offs[k]!]!;
          corner[k] = v;
          if (v < 0) mask |= 1 << k;
        }
        if (mask === 0 || mask === 255) continue;
        let sx = 0;
        let sy = 0;
        let sz = 0;
        let count = 0;
        for (let e = 0; e < 12; e++) {
          const a = EDGE_A[e]!;
          const b = EDGE_B[e]!;
          if (((mask >> a) & 1) === ((mask >> b) & 1)) continue;
          const va = corner[a]!;
          const t = va / (va - corner[b]!);
          sx += CX[a]! + t * (CX[b]! - CX[a]!);
          sy += CY[a]! + t * (CY[b]! - CY[a]!);
          sz += CZ[a]! + t * (CZ[b]! - CZ[a]!);
          count++;
        }
        cellVertex[(z * cy + y) * cx + x] = pos.length / 3;
        pos.push3(ox + (x + sx / count) * stx, oy + (y + sy / count) * sty, oz + (z + sz / count) * stz);
        const c0 = corner[0]!, c1 = corner[1]!, c2 = corner[2]!, c3 = corner[3]!;
        const c4 = corner[4]!, c5 = corner[5]!, c6 = corner[6]!, c7 = corner[7]!;
        const lx = (c1 - c0 + c3 - c2 + c5 - c4 + c7 - c6) / stx;
        const ly = (c2 - c0 + c3 - c1 + c6 - c4 + c7 - c5) / sty;
        const lz = (c4 - c0 + c5 - c1 + c6 - c2 + c7 - c3) / stz;
        const len = Math.sqrt(lx * lx + ly * ly + lz * lz) || 1;
        nor.push3(lx / len, ly / len, lz / len);
      }
    }
  }

  const idx = new IndexBuf();
  const cyx = cy * cx;
  const quad = (a: number, b: number, c: number, d: number, flip: boolean): void => {
    if (a < 0 || b < 0 || c < 0 || d < 0) return;
    if (flip) idx.push6(a, c, b, a, d, c);
    else idx.push6(a, b, c, a, c, d);
  };
  // An edge along an axis from sample (x, y, z) is shared by the four cells round it.
  for (let z = 0; z < nz - 1; z++) {
    for (let y = 0; y < ny - 1; y++) {
      for (let x = 0; x < nx - 1; x++) {
        const s = z * sxy + y * nx + x;
        const inside = values[s]! < 0;
        const cell = z * cyx + y * cx + x;
        if (y > 0 && z > 0 && inside !== values[s + 1]! < 0) {
          quad(cellVertex[cell - cyx - cx]!, cellVertex[cell - cyx]!, cellVertex[cell]!, cellVertex[cell - cx]!, !inside);
        }
        if (x > 0 && z > 0 && inside !== values[s + nx]! < 0) {
          quad(cellVertex[cell - cyx - 1]!, cellVertex[cell - 1]!, cellVertex[cell]!, cellVertex[cell - cyx]!, !inside);
        }
        if (x > 0 && y > 0 && inside !== values[s + sxy]! < 0) {
          quad(cellVertex[cell - cx - 1]!, cellVertex[cell - cx]!, cellVertex[cell]!, cellVertex[cell - 1]!, !inside);
        }
      }
    }
  }
  return {
    positions: pos.data.slice(0, pos.length),
    normals: nor.data.slice(0, nor.length),
    indices: idx.data.slice(0, idx.length),
  };
}
