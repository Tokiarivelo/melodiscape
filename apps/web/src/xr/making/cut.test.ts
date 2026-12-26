import { BoxGeometry, BufferAttribute, type BufferGeometry, type Mesh } from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { describe, expect, it } from 'vitest';
import { makingPlan, OBJECT_LENGTH } from '../../engine/making/plan';
import { MATTER, MATTER_ATTRIBUTE } from '../shapes/matter-shading';
import { CutAssembly, solidsOf } from './cut';

function brick(x: number, y: number, matter: keyof typeof MATTER): BufferGeometry {
  const g = new BoxGeometry(1, 1, 1).translate(x, y, 0);
  g.setAttribute(MATTER_ATTRIBUTE, new BufferAttribute(new Float32Array(24).fill(MATTER[matter]), 1));
  g.setAttribute('color', new BufferAttribute(new Float32Array(72).fill(1), 3));
  return g;
}
const house = (): BufferGeometry => mergeGeometries([brick(0, 0.5, 'stone'), brick(1.5, 0.5, 'stone'), brick(0, 4, 'glass'), brick(0, 7, 'stone'), brick(1.5, 9.5, 'lamp')]);

describe('CutAssembly', () => {
  it('finds the solids of a mesh by the points they share', () => {
    expect(new Set(solidsOf(house(), 1e-4)).size).toBe(5);
  });

  it('lands every solid inside its chapter, none of its points apart from the others', () => {
    const assembly = new CutAssembly(house(), 'building');
    const plan = makingPlan({ durationSec: 100, beats: Array.from({ length: 200 }, (_, i) => i / 2), notes: [], sections: [] }, assembly.chapters, OBJECT_LENGTH);
    assembly.learn(plan, [], { value: 0 });
    expect(assembly.marks).toHaveLength(5);
    assembly.marks.slice(1).forEach((m, i) => expect(m.t).toBeGreaterThanOrEqual(assembly.marks[i]!.t));
    assembly.group.traverse((node) => {
      const lands = (node as Mesh).geometry?.getAttribute('aLands');
      if (!lands) return;
      for (let i = 0; i < lands.count; i++) {
        expect(lands.getX(i)).toBeGreaterThan(0);
        expect(lands.getX(i)).toBeLessThan(plan.madeAt);
        expect(lands.getX(i)).toBe(lands.getX(i - (i % 24)));
      }
    });
    assembly.update(plan.madeAt + 1);
    expect(assembly.whole).toBe(true);
    assembly.dispose();
  });
});
