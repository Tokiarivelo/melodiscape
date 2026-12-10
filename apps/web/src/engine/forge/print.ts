/**
 * Print export of a finished forge object (spec 18 task 12.1, plan i47 § 10.5): triangle meshes to a binary STL,
 * Z up, millimetres, centred on x / y with the base at z = 0. Pure, no Three.js.
 *
 * Sources: the carved figurine is one closed surface-nets mesh (watertight while the block stays inside the baked
 * bounds); a house or a machine is its parts at the final pose, each a closed shell (box, or a capped 16-sided
 * cylinder like the build view). Overlapping shells are unioned by the slicer.
 */
import type { Build } from '@/templates/generated';

/** A triangle mesh in the forge's own frame (y up). `indices` null: every three positions make a triangle. */
export interface TriMesh {
  readonly positions: Float32Array;
  readonly indices: Uint32Array | null;
}

/** Which side of the object `sizeMm` sets: the height (a figurine) or the widest horizontal side (a house, a machine). */
export type PrintFit = 'height' | 'width';

export interface PrintOptions {
  readonly sizeMm: number;
  readonly fit: PrintFit;
}

/** Print sizes of the forge: a 120 mm figurine, a 150 mm house or machine. */
export const PRINT_SIZE_MM = { sculpt: 120, build: 150, assemble: 150 } as const;

const CYLINDER_SIDES = 16;
const STL_HEADER = 80;

function triangleCount(m: TriMesh): number {
  return (m.indices ? m.indices.length : m.positions.length / 3) / 3;
}

function vertexIndex(m: TriMesh, k: number): number {
  return m.indices ? m.indices[k]! : k;
}

/** Bounds in the printer frame (x, −z, y of the forge frame), over all meshes. */
function printBounds(meshes: readonly TriMesh[]): { min: [number, number, number]; max: [number, number, number] } {
  const min: [number, number, number] = [Infinity, Infinity, Infinity];
  const max: [number, number, number] = [-Infinity, -Infinity, -Infinity];
  for (const m of meshes) {
    const p = m.positions;
    for (let i = 0; i < p.length; i += 3) {
      const v = [p[i]!, -p[i + 2]!, p[i + 1]!];
      for (let a = 0; a < 3; a++) {
        if (v[a]! < min[a]!) min[a] = v[a]!;
        if (v[a]! > max[a]!) max[a] = v[a]!;
      }
    }
  }
  return { min, max };
}

/**
 * Binary STL of the meshes: forge y-up becomes printer z-up (x, y, z → x, −z, y, still right-handed), scaled so the
 * fitted side measures `sizeMm`, centred on x / y, base at z = 0. Facet normals come from the winding.
 */
export function encodeStl(meshes: readonly TriMesh[], options: PrintOptions): ArrayBuffer {
  const total = meshes.reduce((n, m) => n + triangleCount(m), 0);
  const buffer = new ArrayBuffer(STL_HEADER + 4 + total * 50);
  const view = new DataView(buffer);
  const header = 'Melodiscape Music Forge print, millimetres, Z up';
  for (let i = 0; i < header.length; i++) view.setUint8(i, header.charCodeAt(i));
  view.setUint32(STL_HEADER, total, true);
  if (total === 0) return buffer;
  const { min, max } = printBounds(meshes);
  const side = options.fit === 'height' ? max[2] - min[2] : Math.max(max[0] - min[0], max[1] - min[1]);
  const s = options.sizeMm / Math.max(side, 1e-9);
  const cx = (min[0] + max[0]) / 2;
  const cy = (min[1] + max[1]) / 2;
  const v = [0, 0, 0, 0, 0, 0, 0, 0, 0];
  let o = STL_HEADER + 4;
  for (const m of meshes) {
    const p = m.positions;
    const n = triangleCount(m);
    for (let t = 0; t < n; t++) {
      for (let c = 0; c < 3; c++) {
        const i = vertexIndex(m, t * 3 + c) * 3;
        v[c * 3] = (p[i]! - cx) * s;
        v[c * 3 + 1] = (-p[i + 2]! - cy) * s;
        v[c * 3 + 2] = (p[i + 1]! - min[2]) * s;
      }
      const ux = v[3]! - v[0]!, uy = v[4]! - v[1]!, uz = v[5]! - v[2]!;
      const wx = v[6]! - v[0]!, wy = v[7]! - v[1]!, wz = v[8]! - v[2]!;
      let nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx;
      const len = Math.hypot(nx, ny, nz) || 1;
      nx /= len;
      ny /= len;
      nz /= len;
      view.setFloat32(o, nx, true);
      view.setFloat32(o + 4, ny, true);
      view.setFloat32(o + 8, nz, true);
      for (let k = 0; k < 9; k++) view.setFloat32(o + 12 + k * 4, v[k]!, true);
      view.setUint16(o + 48, 0, true);
      o += 50;
    }
  }
  return buffer;
}

/**
 * Edges of a mesh that do not close: an undirected edge used by an odd number of triangles (a hole's rim) counts as
 * open. Positions are welded by exact value, so a non-indexed shell is checked like an indexed one. 0 = watertight.
 */
export function openEdges(mesh: TriMesh): number {
  const id = new Map<string, number>();
  const p = mesh.positions;
  const weld = (k: number): number => {
    const i = vertexIndex(mesh, k) * 3;
    const key = `${p[i]},${p[i + 1]},${p[i + 2]}`;
    let w = id.get(key);
    if (w === undefined) {
      w = id.size;
      id.set(key, w);
    }
    return w;
  };
  const uses = new Map<string, number>();
  const n = triangleCount(mesh);
  for (let t = 0; t < n; t++) {
    const a = weld(t * 3), b = weld(t * 3 + 1), c = weld(t * 3 + 2);
    for (const [x, y] of [[a, b], [b, c], [c, a]] as const) {
      const key = x < y ? `${x}:${y}` : `${y}:${x}`;
      uses.set(key, (uses.get(key) ?? 0) + 1);
    }
  }
  let open = 0;
  for (const count of uses.values()) if (count % 2 === 1) open++;
  return open;
}

/** Unit box (side 1, centred) as 12 outward triangles. */
function unitBox(): number[] {
  const out: number[] = [];
  const quad = (a: number[], b: number[], c: number[], d: number[]) => out.push(...a, ...b, ...c, ...a, ...c, ...d);
  const h = 0.5;
  quad([h, -h, -h], [h, h, -h], [h, h, h], [h, -h, h]); // +x
  quad([-h, -h, h], [-h, h, h], [-h, h, -h], [-h, -h, -h]); // −x
  quad([-h, h, -h], [-h, h, h], [h, h, h], [h, h, -h]); // +y
  quad([-h, -h, h], [-h, -h, -h], [h, -h, -h], [h, -h, h]); // −y
  quad([-h, -h, h], [h, -h, h], [h, h, h], [-h, h, h]); // +z
  quad([h, -h, -h], [-h, -h, -h], [-h, h, -h], [h, h, -h]); // −z
  return out;
}

/** Unit cylinder (diameter 1, height 1, axis y, centred), capped: 4 × sides outward triangles. */
function unitCylinder(sides = CYLINDER_SIDES): number[] {
  const out: number[] = [];
  const at = (i: number): [number, number] => {
    const a = ((i % sides) / sides) * Math.PI * 2;
    return [Math.cos(a) * 0.5, Math.sin(a) * 0.5];
  };
  for (let i = 0; i < sides; i++) {
    const [x0, z0] = at(i);
    const [x1, z1] = at(i + 1);
    out.push(x0, -0.5, z0, x0, 0.5, z0, x1, 0.5, z1, x0, -0.5, z0, x1, 0.5, z1, x1, -0.5, z1); // side
    out.push(0, 0.5, 0, x1, 0.5, z1, x0, 0.5, z0); // top
    out.push(0, -0.5, 0, x0, -0.5, z0, x1, -0.5, z1); // bottom
  }
  return out;
}

const BOX = unitBox();
const CYLINDER = unitCylinder();

/**
 * The finished build object as closed part shells at their final pose (size, then rotation x then y as Three.js's
 * `XYZ` Euler with z = 0, then position), one non-indexed mesh.
 */
export function buildPrintMesh(build: Build): TriMesh {
  const total = build.parts.reduce((n, p) => n + (p.primitive === 'cylinder' ? CYLINDER.length : BOX.length), 0);
  const out = new Float32Array(total);
  let o = 0;
  for (const part of build.parts) {
    const unit = part.primitive === 'cylinder' ? CYLINDER : BOX;
    const cx = Math.cos(part.rotationX), sx = Math.sin(part.rotationX);
    const cy = Math.cos(part.rotationY), sy = Math.sin(part.rotationY);
    for (let i = 0; i < unit.length; i += 3) {
      const x = unit[i]! * part.size.x, y = unit[i + 1]! * part.size.y, z = unit[i + 2]! * part.size.z;
      // R = Rx · Ry: rotate about y first, then about x.
      const x1 = x * cy + z * sy, z1 = -x * sy + z * cy;
      const y2 = y * cx - z1 * sx, z2 = y * sx + z1 * cx;
      out[o++] = x1 + part.position.x;
      out[o++] = y2 + part.position.y;
      out[o++] = z2 + part.position.z;
    }
  }
  return { positions: out, indices: null };
}
