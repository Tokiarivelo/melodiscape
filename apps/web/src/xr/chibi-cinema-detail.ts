/**
 * What the light copy of a figure lost, laid back on it in the cinema mode only: `detail.glb`, written by `motion/detail.py` (skill `chibi-cinema`).
 * The figure keeps its bones, its moves and its triangles; its points are cut along the seams of two pictures that hold how the full model differs from it:
 * by its normals (at rest, turned with the bones by the shader) and by its colours.
 */
import { BufferAttribute, BufferGeometry, LinearFilter, LinearMipmapLinearFilter, NoColorSpace, Texture, type InterleavedBufferAttribute, type Material, type Mesh, type MeshStandardMaterial, type Object3D } from 'three';

export interface DetailPart {
  name: string;
  /** Points of the light part this was made for: another file is refused. */
  points: number;
  /** For each new point, the one it was. */
  old: Uint16Array | Uint32Array;
  uv: Uint16Array;
  index: Uint16Array | Uint32Array;
}

export interface DetailFile {
  parts: DetailPart[];
  /** JPEG pictures. */
  normal: Uint8Array<ArrayBuffer>;
  colour: Uint8Array<ArrayBuffer>;
}

/** What a material needs to draw it; read by `CinemaMatter`. */
export interface DetailMaps {
  normal: Texture;
  colour: Texture;
}

interface Told {
  parts: { name: string; points: number; old: number; uv: number; index: number }[];
  normal: number;
  colour: number;
}

/** Null when it is not such a file. */
export function readDetail(file: ArrayBuffer): DetailFile | null {
  try {
    const view = new DataView(file);
    if (view.getUint32(0, true) !== 0x46546c67) return null;
    const long = view.getUint32(12, true);
    const json = JSON.parse(new TextDecoder().decode(new Uint8Array(file, 20, long))) as {
      bufferViews: { byteOffset: number; byteLength: number }[];
      scenes: { extras?: { detail?: Told } }[];
    };
    const told = json.scenes[0]?.extras?.detail;
    if (!told) return null;
    const bytes = (n: number): Uint8Array<ArrayBuffer> => {
      const { byteOffset, byteLength } = json.bufferViews[n]!;
      return new Uint8Array(file.slice(28 + long + byteOffset, 28 + long + byteOffset + byteLength));
    };
    return {
      parts: told.parts.map((p) => {
        const uv = new Uint16Array(bytes(p.uv).buffer);
        // Two bytes a number when the count allows it.
        const numbers = (n: number, count: number): Uint16Array | Uint32Array => (count < 65536 ? new Uint16Array(bytes(n).buffer) : new Uint32Array(bytes(n).buffer));
        return { name: p.name, points: p.points, old: numbers(p.old, p.points), uv, index: numbers(p.index, uv.length / 2) };
      }),
      normal: bytes(told.normal),
      colour: bytes(told.colour),
    };
  } catch {
    return null;
  }
}

/** The values of `source` for the points `old`, in the same packing. */
function picked(source: BufferAttribute | InterleavedBufferAttribute, old: DetailPart['old']): BufferAttribute {
  const size = source.itemSize;
  const interleaved = 'data' in source;
  const [array, stride, first] = interleaved ? [source.data.array, source.data.stride, source.offset] : [source.array, size, 0];
  const Kind = array.constructor as new (n: number) => Float32Array;
  const out = new Kind(old.length * size);
  for (let i = 0; i < old.length; i++) for (let k = 0; k < size; k++) out[i * size + k] = array[old[i]! * stride + first + k]!;
  return new BufferAttribute(out, size, source.normalized);
}

/** A part cut along the seams; null when the part is not the one the file was made for. */
export function cutGeometry(geometry: BufferGeometry, part: DetailPart): BufferGeometry | null {
  if (geometry.getAttribute('position')?.count !== part.points || Object.keys(geometry.morphAttributes).length > 0) return null;
  const out = new BufferGeometry();
  for (const [name, source] of Object.entries(geometry.attributes)) if (!name.startsWith('uv')) out.setAttribute(name, picked(source as BufferAttribute, part.old));
  out.setAttribute('uv', new BufferAttribute(part.uv, 2, true));
  out.setIndex(new BufferAttribute(part.index, 1));
  return out;
}

async function picture(bytes: Uint8Array<ArrayBuffer>): Promise<Texture> {
  const texture = new Texture(await createImageBitmap(new Blob([bytes], { type: 'image/jpeg' }), { colorSpaceConversion: 'none' }));
  texture.colorSpace = NoColorSpace;
  texture.flipY = false;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.magFilter = LinearFilter;
  texture.anisotropy = 4;
  texture.needsUpdate = true;
  return texture;
}

/** The detail of one figure: put on it, taken off, thrown away. */
export class ChibiDetail {
  private readonly worn = new Map<Mesh, { geometry: BufferGeometry; material: Material | Material[] }>();
  private readonly twins = new Map<Material, MeshStandardMaterial>();

  private constructor(
    private readonly file: DetailFile,
    private readonly maps: DetailMaps,
  ) {}

  /** Null when the file cannot be read. */
  static async load(url: string): Promise<ChibiDetail | null> {
    try {
      const answer = await fetch(url);
      const file = answer.ok ? readDetail(await answer.arrayBuffer()) : null;
      if (!file) return null;
      const [normal, colour] = await Promise.all([picture(file.normal), picture(file.colour)]);
      return new ChibiDetail(file, { normal, colour });
    } catch {
      return null;
    }
  }

  /** Answers how many parts took it. */
  putOn(root: Object3D): number {
    const parts = new Map(this.file.parts.map((p) => [p.name, p]));
    root.traverse((node) => {
      const mesh = node as Mesh;
      const part = mesh.isMesh && !this.worn.has(mesh) ? parts.get(mesh.name) : undefined;
      const material = mesh.material as MeshStandardMaterial;
      if (!part || !material.isMeshStandardMaterial) return;
      const geometry = cutGeometry(mesh.geometry, part);
      if (!geometry) return;
      this.worn.set(mesh, { geometry: mesh.geometry, material });
      let twin = this.twins.get(material);
      if (!twin) {
        twin = material.clone();
        twin.defines = { ...twin.defines, CHIBI_DETAIL: '' };
        twin.userData = { detail: this.maps };
        this.twins.set(material, twin);
      }
      mesh.geometry = geometry;
      mesh.material = twin;
    });
    return this.worn.size;
  }

  takeOff(): void {
    for (const [mesh, { geometry, material }] of this.worn) {
      mesh.geometry.dispose();
      mesh.geometry = geometry;
      mesh.material = material;
    }
    for (const twin of this.twins.values()) twin.dispose();
    this.worn.clear();
    this.twins.clear();
  }

  dispose(): void {
    this.takeOff();
    for (const map of [this.maps.normal, this.maps.colour]) {
      (map.image as ImageBitmap).close();
      map.dispose();
    }
  }
}
