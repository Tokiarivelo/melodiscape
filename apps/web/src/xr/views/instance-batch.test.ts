import { BoxGeometry, Group, InstancedMesh, Matrix4, MeshBasicMaterial, PlaneGeometry, Color } from 'three';
import { describe, expect, it } from 'vitest';
import { InstanceBatch, batchableGeometries, batchingWanted } from './instance-batch';

const source = (geometry: BoxGeometry | PlaneGeometry, material: MeshBasicMaterial, count: number): InstancedMesh => {
  const mesh = new InstancedMesh(geometry, material, 8);
  for (let i = 0; i < 8; i += 1) {
    mesh.setMatrixAt(i, new Matrix4().makeTranslation(i, 0, 0));
    mesh.setColorAt(i, new Color(1, 0, 0));
  }
  mesh.count = count;
  return mesh;
};

describe('batchableGeometries', () => {
  it('gives every geometry the same attributes (a missing colour is white) and an index', () => {
    const plain = new BoxGeometry().toNonIndexed();
    const coloured = new PlaneGeometry();
    coloured.setAttribute('color', coloured.getAttribute('position').clone());
    const [a, b] = batchableGeometries([plain, coloured]);
    expect(Object.keys(a!.attributes).sort()).toEqual(Object.keys(b!.attributes).sort());
    expect(a!.getAttribute('color').getX(0)).toBe(1);
    expect(a!.index!.count).toBe(plain.getAttribute('position').count);
    expect(b!.index!.count).toBe(coloured.index!.count);
  });
});

describe('InstanceBatch', () => {
  it('draws the live instances of every source with one mesh, and the sources leave the scene', () => {
    const parent = new Group();
    const material = new MeshBasicMaterial();
    const a = source(new BoxGeometry(), material, 3);
    const b = source(new PlaneGeometry(), material, 2);
    parent.add(a, b);
    const batch = new InstanceBatch(parent, 'test:batch', material, 8);
    batch.setSources([a, b]);
    batch.sync();
    expect(parent.children).toEqual([batch.mesh]);
    expect(batch.drawn).toBe(5);
    const m = new Matrix4();
    batch.mesh!.getMatrixAt(4, m);
    expect(m.elements[12]).toBe(1); // b's second instance
    a.count = 1;
    b.visible = false; // a model not loaded yet: not drawn
    batch.sync();
    expect(batch.drawn).toBe(1);
    batch.dispose();
    expect(parent.children).toHaveLength(0);
  });

  it('rebuilds when a model loads, and skips a source that moved to another material', () => {
    const parent = new Group();
    const material = new MeshBasicMaterial();
    const a = source(new BoxGeometry(), material, 2);
    const b = source(new BoxGeometry(), material, 2);
    const batch = new InstanceBatch(parent, 'test:batch', material, 8);
    batch.setSources([a, b]);
    batch.sync();
    const first = batch.mesh;
    b.geometry = new PlaneGeometry(); // its model has loaded
    batch.sync();
    expect(batch.mesh).not.toBe(first);
    expect(batch.drawn).toBe(4);
    b.material = new MeshBasicMaterial(); // authored material: drawn by its own batch
    batch.sync();
    expect(batch.drawn).toBe(2);
    batch.dispose();
  });

  it('is used at the headset tier only (no multiview in the test browser)', () => {
    expect(batchingWanted('high')).toBe(false);
    expect(batchingWanted('low')).toBe(true);
  });
});
