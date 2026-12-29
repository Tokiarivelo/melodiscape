// @vitest-environment node
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { BufferAttribute, BufferGeometry, MeshBasicMaterial } from 'three';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { bakedOf, lightened, readLists, withBakedLists } from './baked-lods';
import { levelsOf, lodLists } from './lod-twins';
import { LOD_ATTRIBUTE, MATTER, MATTER_ATTRIBUTE, splitGlass } from './matter-shading';

const DIR = join(process.cwd(), 'public/models');
const bufferOf = (file: string): ArrayBuffer => {
  const b = readFileSync(join(DIR, file));
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer;
};
const headOf = (data: ArrayBuffer): { vertices: number; triangles: number; levels: ([number, number] | null)[] } =>
  JSON.parse(new TextDecoder().decode(new Uint8Array(data, 4, new DataView(data).getUint32(0, true)))) as never;
/** Vertices and triangles of a model, read from the head of its file. */
const sizeOf = (data: ArrayBuffer): { vertices: number; triangles: number } => {
  const json = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 20, new DataView(data).getUint32(12, true)))) as {
    accessors: { count: number }[];
    meshes: { primitives: { attributes: { POSITION: number }; indices: number }[] }[];
  };
  const all = json.meshes.flatMap((m) => m.primitives);
  return { vertices: all.reduce((n, p) => n + json.accessors[p.attributes.POSITION]!.count, 0), triangles: all.reduce((n, p) => n + json.accessors[p.indices]!.count, 0) / 3 };
};
const lists = readdirSync(DIR).filter((f) => f.endsWith('.lod'));

describe('lists of triangles worked out beforehand', () => {
  it('each belongs to the model as it is now (after a change: scripts/blender/lods/build.mjs NAME)', () => {
    expect(lists.length).toBeGreaterThan(200);
    for (const f of lists) {
      const model = join(DIR, f.replace('.lod', '.glb'));
      expect(existsSync(model), f).toBe(true);
      const { vertices, triangles } = headOf(bufferOf(f));
      expect({ f, vertices, triangles }).toEqual({ f, ...sizeOf(bufferOf(f.replace('.lod', '.glb'))) });
    }
  });

  it('fewer and fewer triangles, all of them of the model', async () => {
    for (const f of ['ride_car.lod', 'cable_cabin.lod', lists[0]!]) {
      const head = headOf(bufferOf(f));
      const read = (await readLists(bufferOf(f), head))!;
      let before = head.triangles * 3;
      for (const list of read) {
        if (!list) continue;
        expect(list.length % 3).toBe(0);
        expect(list.length).toBeLessThan(before);
        expect(list.reduce((a, b) => Math.max(a, b), 0)).toBeLessThan(head.vertices);
        before = list.length;
      }
    }
  });

  it('a file made from another state of the model, or something else than a file, is not used', async () => {
    const head = headOf(bufferOf('ride_car.lod'));
    expect(await readLists(bufferOf('ride_car.lod'), { ...head, vertices: head.vertices + 1 })).toBeNull();
    expect(await readLists(new TextEncoder().encode('<html>not found</html>').buffer as ArrayBuffer, head)).toBeNull();
  });
});

/** Four triangles apart, the last one of glass. */
function model(): BufferGeometry {
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(Float32Array.from({ length: 36 }, (_, i) => i), 3));
  g.setAttribute(MATTER_ATTRIBUTE, new BufferAttribute(Float32Array.from({ length: 12 }, (_, i) => (i < 9 ? MATTER.steel : MATTER.glass)), 1));
  g.setIndex(Array.from({ length: 12 }, (_, i) => i));
  g.userData.lods = [Uint32Array.from([0, 1, 2, 3, 4, 5, 9, 10, 11]), null, Uint32Array.from([3, 4, 5]), null];
  return g;
}

describe('what is drawn from them', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('the walls and the panes each keep their share, for their own vertices', () => {
    const [walls, panes] = splitGlass(model());
    const xs = (g: BufferGeometry, list: ArrayLike<number>): number[] => Array.from(list, (v) => g.getAttribute('position').getX(v) / 3);
    expect(xs(walls, bakedOf(walls)![0]!)).toEqual([0, 1, 2, 3, 4, 5]);
    expect(xs(panes!, bakedOf(panes!)![0]!)).toEqual([9, 10, 11]);
  });

  it('one level for each list that saves something, from near to far', () => {
    const levels = levelsOf([{ geometry: model(), material: new MeshBasicMaterial() }], [30, 150]);
    expect(levels[0]).toMatchObject({ name: 'near', from: 0 });
    expect(levels.map((l) => l.geometries[0]!.index!.count)).toEqual([12, 9, 3]);
    for (let i = 1; i < levels.length; i += 1) expect(levels[i]!.from).toBeGreaterThan(levels[i - 1]!.from);
  });

  it('a model without its file is drawn as before', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response('', { status: 404 })));
    const g = model();
    delete g.userData.lods;
    expect(bakedOf(await withBakedLists(g, '/models/none.lod'))).toBeNull();
    vi.stubGlobal('fetch', vi.fn(async () => { throw new Error('offline'); }));
    expect(await withBakedLists(g, '/models/none.lod')).toBe(g);
  });
});

describe('the model of the light tier', () => {
  /** Ten triangles of their own corners, the last two standing for the whole from afar. */
  const model = (): BufferGeometry => {
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(Float32Array.from({ length: 90 }, (_, i) => i), 3));
    g.setAttribute(LOD_ATTRIBUTE, new BufferAttribute(Uint8Array.from({ length: 30 }, (_, i) => (i >= 24 ? 3 : i >= 12 ? 2 : 0)), 1));
    g.setIndex(Array.from({ length: 30 }, (_, i) => i));
    return g;
  };
  const corners = (g: BufferGeometry, list: ArrayLike<number>): number[] => Array.from(list, (v) => g.getAttribute('position').getX(v));
  const drawn = (g: BufferGeometry): number[][] => levelsOf([{ geometry: g, material: new MeshBasicMaterial() }], [28, 130]).map((l) => corners(l.geometries[0]!, l.geometries[0]!.index!.array));

  it('begins at 8 mm from the true shape, draws the same from there on, and keeps no vertex that nobody draws', () => {
    for (const mid of [null, Uint32Array.from([0, 1, 2, 24, 25, 26])]) {
      const whole = model();
      whole.userData.lods = [Uint32Array.from([0, 1, 2, 3, 4, 5, 12, 13, 14, 15, 16, 17]), mid, Uint32Array.from([24, 25, 26]), null];
      const light = lightened(whole, lodLists(whole), LOD_ATTRIBUTE);
      expect(drawn(light)).toEqual(drawn(whole).slice(1));
      const used = new Set([light.index!.array, ...bakedOf(light)!].flatMap((l) => (l ? Array.from(l) : [])));
      expect(used.size).toBe(light.getAttribute('position').count);
      expect(light.getAttribute('position').count).toBeLessThan(30);
    }
  });

  it('is the model itself when its lists save nothing up close', () => {
    const whole = model();
    expect(lightened(whole, lodLists(whole), LOD_ATTRIBUTE)).toBe(whole);
    whole.userData.lods = [null, Uint32Array.from([0, 1, 2]), null, null];
    expect(lightened(whole, lodLists(whole), LOD_ATTRIBUTE)).toBe(whole);
  });

  it('the walls of a model with panes share its vertices, the panes have their own', () => {
    const g = model();
    g.setAttribute(MATTER_ATTRIBUTE, new BufferAttribute(Uint8Array.from({ length: 30 }, (_, i) => (i < 3 ? MATTER.glass : MATTER.steel)), 1));
    const [walls, panes] = splitGlass(g);
    expect(walls.getAttribute('position')).toBe(g.getAttribute('position'));
    expect(walls.index!.count).toBe(27);
    expect(panes!.getAttribute('position').count).toBe(3);
  });
});
