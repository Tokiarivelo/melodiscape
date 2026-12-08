import { BoxGeometry, DoubleSide, Group, Mesh, MeshBasicMaterial } from 'three';
import { describe, expect, it } from 'vitest';
import { singlePassTransparent } from './low-tier';

describe('singlePassTransparent', () => {
  it('draws only transparent double-sided materials in one pass', () => {
    const root = new Group();
    const both = new MeshBasicMaterial({ transparent: true, side: DoubleSide });
    const opaque = new MeshBasicMaterial({ side: DoubleSide });
    const front = new MeshBasicMaterial({ transparent: true });
    for (const m of [both, opaque, front]) root.add(new Mesh(new BoxGeometry(), m));
    expect(singlePassTransparent(root)).toBe(1);
    expect(both.forceSinglePass).toBe(true);
    expect(opaque.forceSinglePass).toBe(false);
    expect(front.forceSinglePass).toBe(false);
    expect(singlePassTransparent(root)).toBe(0); // idempotent
  });
});
