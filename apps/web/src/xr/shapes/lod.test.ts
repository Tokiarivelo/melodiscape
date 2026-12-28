import { BoxGeometry, BufferAttribute, BufferGeometry, PlaneGeometry, SphereGeometry } from 'three';
import { describe, expect, it } from 'vitest';
import { clusterIndex, lightenStandIn, LOD_MAX_TRIANGLES, LOD_STAND_IN_TRIANGLES, modelDetailOf, QEM_INPUT_MAX, simplifyGeometry, targetTriangles, triangleCount } from './lod';

describe('model level of detail', () => {
  const sphere = () => new SphereGeometry(1, 64, 48); // ~6 k triangles

  it('keeps a geometry that already fits', () => {
    const g = new SphereGeometry(1, 8, 6);
    expect(simplifyGeometry(g, 1000)).toBe(g);
  });

  it('meets the triangle target and keeps the size of the model', () => {
    const g = sphere();
    const low = simplifyGeometry(g, LOD_MAX_TRIANGLES.low);
    expect(triangleCount(low)).toBeLessThanOrEqual(LOD_MAX_TRIANGLES.low);
    expect(triangleCount(low)).toBeGreaterThan(LOD_MAX_TRIANGLES.low / 8);
    low.computeBoundingBox();
    expect(low.boundingBox!.max.y).toBeCloseTo(1, 1);
    expect(low.boundingBox!.min.x).toBeCloseTo(-1, 1);
    expect(triangleCount(g)).toBeGreaterThan(5000); // the input is not changed
  });

  it('keeps every attribute of the kept vertices', () => {
    const low = simplifyGeometry(sphere(), 300);
    expect(Object.keys(low.attributes).sort()).toEqual(['normal', 'position', 'uv']);
  });

  it('is deterministic', () => {
    expect(Array.from(clusterIndex(sphere(), 11))).toEqual(Array.from(clusterIndex(sphere(), 11)));
  });

  it('never merges vertices of clearly different colours', () => {
    // Two triangles sharing one place but painted red and white: they must both survive a coarse grid.
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(new Float32Array([0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0]), 3));
    g.setAttribute('color', new BufferAttribute(new Float32Array([1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1]), 3));
    expect(clusterIndex(g, 4).length / 3).toBe(2);
  });

  it('low detail is capped, full detail is not', () => {
    const g = sphere();
    expect(targetTriangles(g, 'low')).toBe(LOD_MAX_TRIANGLES.low);
    expect(targetTriangles(g, 'full')).toBe(triangleCount(g));
  });

  it('keeps the walls of a tall model', () => {
    const tower = new BoxGeometry(1, 10, 1, 4, 40, 4);
    const low = simplifyGeometry(tower, 400);
    low.computeBoundingBox();
    expect(low.boundingBox!.max.x - low.boundingBox!.min.x).toBeGreaterThan(0.6);
    expect(triangleCount(low)).toBeGreaterThan(12);
  });
});

describe('compaction and tiers', () => {
  it('keeps only the vertices the simplified triangles use', () => {
    const g = new SphereGeometry(1, 64, 48);
    const low = simplifyGeometry(g, 300);
    expect(low.attributes.position!.count).toBeLessThan(g.attributes.position!.count / 4);
    const used = new Set(Array.from(low.index!.array)).size;
    expect(low.attributes.position!.count - used).toBeLessThanOrEqual(6); // plus the extreme vertices that hold the box
  });

  it('maps the render tier to a model detail', () => {
    expect(modelDetailOf('high')).toBe('full');
    expect(modelDetailOf('low')).toBe('low');
  });
});

describe('quadric edge collapse', () => {
  it('keeps the shape of a flat-shaded model far better than its size suggests', () => {
    // Flat shading splits every corner: the collapse must weld positions to make any progress.
    const g = new SphereGeometry(1, 48, 32).toNonIndexed();
    g.computeVertexNormals();
    const low = simplifyGeometry(g, 300);
    expect(triangleCount(low)).toBeLessThanOrEqual(300);
    expect(triangleCount(low)).toBeGreaterThan(200); // the collapse, not a coarse grid, did it
    low.computeBoundingBox();
    expect(low.boundingBox!.max.y).toBeCloseTo(1, 1);
    expect(low.boundingBox!.min.z).toBeCloseTo(-1, 1);
  });

  it('keeps a flat wall flat and its border in place', () => {
    const wall = new PlaneGeometry(4, 10, 20, 50);
    const low = simplifyGeometry(wall, 50);
    low.computeBoundingBox();
    const b = low.boundingBox!;
    expect(b.max.x - b.min.x).toBeCloseTo(4, 3);
    expect(b.max.y - b.min.y).toBeCloseTo(10, 3);
    expect(b.max.z - b.min.z).toBeCloseTo(0, 6);
  });

  it('clusters a very large model first and still meets the target', () => {
    const big = new SphereGeometry(1, 160, 100); // ~32 k triangles
    expect(triangleCount(big)).toBeGreaterThan(QEM_INPUT_MAX);
    expect(triangleCount(simplifyGeometry(big, 400))).toBeLessThanOrEqual(400);
  });
});

describe('bounding box', () => {
  it('stays the authored one when a thin extreme part is simplified away', () => {
    // A box with a needle on top: the needle defines the height; losing it would rescale the model when fitted.
    const body = new BoxGeometry(1, 1, 1, 12, 12, 12).toNonIndexed();
    const needle = new BoxGeometry(0.01, 2, 0.01).translate(0, 2, 0).toNonIndexed();
    const pos = new Float32Array([...body.attributes.position!.array, ...needle.attributes.position!.array]);
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(pos, 3));
    g.computeBoundingBox();
    const low = simplifyGeometry(g, 40);
    low.computeBoundingBox();
    expect(low.boundingBox!.max.y).toBeCloseTo(g.boundingBox!.max.y, 6);
    expect(low.boundingBox!.min.x).toBeCloseTo(g.boundingBox!.min.x, 6);
  });
});

describe('lighter stand-ins at the low tier', () => {
  /** One model: `detail` drawn up close (`_lod` 2), `stand` its plain volume for the distance (`_lod` 3). */
  const model = (detail: BufferGeometry, stand: BufferGeometry): BufferGeometry => {
    const parts = [detail, stand];
    const position: number[] = [];
    const rank: number[] = [];
    const index: number[] = [];
    parts.forEach((g, n) => {
      const base = position.length / 3;
      const pos = g.attributes.position!;
      for (let v = 0; v < pos.count; v += 1) {
        position.push(pos.getX(v), pos.getY(v), pos.getZ(v));
        rank.push(n === 0 ? 2 : 3);
      }
      const count = g.index ? g.index.count : pos.count;
      for (let i = 0; i < count; i += 1) index.push(base + (g.index ? g.index.getX(i) : i));
    });
    const out = new BufferGeometry();
    out.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
    out.setAttribute('_lod', new BufferAttribute(new Float32Array(rank), 1));
    out.setIndex(new BufferAttribute(new Uint32Array(index), 1));
    return out;
  };
  /** Triangles of each rank, read from the first corner as the twins read them. */
  const ranks = (g: BufferGeometry): number[] => {
    const r = g.getAttribute('_lod');
    const c = [0, 0, 0, 0];
    for (let i = 0; i < g.index!.count; i += 3) c[Math.round(r.getX(g.index!.getX(i)))]! += 1;
    return c;
  };

  it('brings a heavy stand-in down and keeps the detailed parts and the vertices', () => {
    const g = model(new BoxGeometry(1, 1, 1, 4, 4, 4), new SphereGeometry(1, 64, 48));
    const before = ranks(g);
    const out = lightenStandIn(g, '_lod', LOD_STAND_IN_TRIANGLES);
    const after = ranks(out);
    expect(before[3]).toBeGreaterThan(5000);
    expect(after[2]).toBe(before[2]);
    expect(after[3]).toBeLessThanOrEqual(LOD_STAND_IN_TRIANGLES);
    expect(after[3]).toBeGreaterThan(LOD_STAND_IN_TRIANGLES / 4);
    expect(out.attributes.position).toBe(g.attributes.position);
    expect(ranks(g)).toEqual(before); // the input is not changed
  });

  it('keeps a model whose stand-in already fits, or that has none', () => {
    const small = model(new SphereGeometry(1, 32, 24), new SphereGeometry(1, 8, 6));
    expect(lightenStandIn(small, '_lod', LOD_STAND_IN_TRIANGLES)).toBe(small);
    const plain = new SphereGeometry(1, 64, 48);
    expect(lightenStandIn(plain, '_lod', LOD_STAND_IN_TRIANGLES)).toBe(plain);
  });

  it('keeps the authored stand-in when a lighter one would lose its surface', () => {
    // Thousands of tiny loose triangles (a sea fan's twigs, in the extreme): no collapse keeps their surface.
    const twigs = new BufferGeometry();
    const p: number[] = [];
    for (let i = 0; i < 6000; i += 1) {
      const x = ((i * 37) % 101) / 10, y = ((i * 53) % 97) / 10, z = ((i * 71) % 89) / 10;
      p.push(x, y, z, x + 0.01, y, z, x, y + 0.01, z);
    }
    twigs.setAttribute('position', new BufferAttribute(new Float32Array(p), 3));
    const g = model(new BoxGeometry(1, 1, 1), twigs);
    expect(lightenStandIn(g, '_lod', LOD_STAND_IN_TRIANGLES)).toBe(g);
  });
});

