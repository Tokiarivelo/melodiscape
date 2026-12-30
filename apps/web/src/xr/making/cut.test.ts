import { BoxGeometry, BufferAttribute, type BufferGeometry, type Mesh } from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { describe, expect, it } from 'vitest';
import { makingPlan, OBJECT_LENGTH } from '../../engine/making/plan';
import { INSIDES } from '../../engine/making/machines';
import { AXLES, BODY, ENGINE, FRAME, LEAVES_S, ROAD_CHAPTERS, WHEELS } from '../../engine/making/mechanics';
import { MATTER, MATTER_ATTRIBUTE, STEP_ATTRIBUTE } from '../shapes/matter-shading';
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

  it('builds a vehicle on its running gear, and takes the stands away', () => {
    const machine = INSIDES.car_sedan!;
    const panel = brick(0, 0, 'livery').scale(4.4, 1.2, 1.8).translate(0, 0.9, 0);
    const tyres = [1.4, -1.4].flatMap((x) => [-0.8, 0.8].map((z) => brick(0, 0, 'rubber').scale(0.7, 0.7, 0.2).translate(x, 0.35, z)));
    const steps = [ENGINE * 10000, ENGINE * 10000 + 64 + 7, FRAME * 10000 + 5, FRAME * 10000 + 64 + 6, AXLES * 10000 + 4 + 32];
    const file = mergeGeometries(
      steps.map((step, i) => {
        const g = brick(0, 0, 'steel').scale(0.3, 0.3, 0.3).translate(-1.5 + i * 0.7, 0.4, 0);
        g.setAttribute(STEP_ATTRIBUTE, new BufferAttribute(new Float32Array(24).fill(step), 1));
        return g;
      }),
    );
    const assembly = new CutAssembly(mergeGeometries([panel, ...tyres]), 'vehicle', null, { machine, file });
    expect(assembly.chapters).toBe(ROAD_CHAPTERS);
    const plan = makingPlan({ durationSec: 100, beats: Array.from({ length: 200 }, (_, i) => i / 2), notes: [], sections: [] }, assembly.chapters, OBJECT_LENGTH);
    assembly.learn(plan, [], { value: 0 });
    // Five parts of the gear, four wheels, one shell: nothing is cut in plates.
    expect(assembly.marks).toHaveLength(10);
    const landed = plan.stages.map((s) => assembly.marks.filter((m) => m.t >= s.start && m.t < s.end).length);
    expect([landed[ENGINE], landed[FRAME], landed[AXLES], landed[WHEELS], landed[BODY]]).toEqual([2, 2, 1, 4, 1]);
    const leaves = new Set<number>();
    assembly.group.traverse((node) => {
      const runs = (node as Mesh).geometry?.getAttribute('aRuns');
      if (runs) for (let i = 0; i < runs.count; i++) if (runs.getX(i) < plan.durationSec) leaves.add(runs.getX(i));
    });
    expect(leaves.size).toBe(2);
    for (const t of leaves) expect(t + LEAVES_S).toBeLessThan(plan.madeAt);
    // The eye is on the engine first, on all of it afterwards.
    expect(assembly.focus(1)!.reach).toBeLessThan(0.4 * assembly.focus(plan.madeAt)!.reach);
    assembly.dispose();
  });

  it('cuts the skin of a ship in sheets that share their edges, and keeps its mast whole', () => {
    const file = brick(0, 0, 'steel').scale(0.5, 0.5, 0.5);
    file.setAttribute(STEP_ATTRIBUTE, new BufferAttribute(new Float32Array(24).fill(0), 1));
    const side = new BoxGeometry(11, 1.4, 0.1, 22, 4, 1).translate(0, 0, 1.6);
    side.setAttribute(MATTER_ATTRIBUTE, new BufferAttribute(new Float32Array(side.getAttribute('position').count).fill(MATTER.paint), 1));
    const mast = brick(0, 0, 'steel').scale(0.2, 12, 0.2).translate(0, 7, 0);
    const flat = (g: BufferGeometry): BufferGeometry => {
      const made = g.clone();
      for (const name of Object.keys(made.attributes)) if (name !== 'position' && name !== MATTER_ATTRIBUTE) made.deleteAttribute(name);
      return made;
    };
    const assembly = new CutAssembly(mergeGeometries([flat(side), flat(mast)]), 'vehicle', null, { machine: INSIDES.boat_sail!, file });
    const plan = makingPlan({ durationSec: 100, beats: Array.from({ length: 200 }, (_, i) => i / 2), notes: [], sections: [] }, assembly.chapters, OBJECT_LENGTH);
    assembly.learn(plan, [], { value: 0 });
    // One part of the engine, one mast, and eight sheets of 1.5 m.
    expect(assembly.marks).toHaveLength(10);
    assembly.dispose();
  });
});
