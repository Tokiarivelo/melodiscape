import { InstancedMesh, Matrix4, PerspectiveCamera, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import type { Ruin } from '../../engine/duel/types';
import { swingOf } from './fight-jolt';
import { cutReel, toldClips } from './fight-reel';
import { flightOf, FightRuin } from './fight-ruin';

const camera = new PerspectiveCamera();
const one = (more: Partial<Ruin> = {}): Ruin => ({ x: 0.4, power: 0.8, age: 3, seed: 0.3, ...more });
const counts = (ruin: FightRuin): number[] => ruin.group.children.map((mesh) => (mesh as InstancedMesh).count);
const places = (ruin: FightRuin): string => JSON.stringify(ruin.group.children.map((mesh) => Array.from((mesh as InstancedMesh).instanceMatrix.array.slice(0, 16 * (mesh as InstancedMesh).count))));

describe('what the fight breaks', () => {
  it('a stone falls, jumps once and lies still, never under the floor', () => {
    const rest = flightOf(9, 1, 2);
    for (let t = 0; t < 3; t += 0.02) expect(flightOf(t, 1, 2, 0.4).up).toBeGreaterThanOrEqual(0);
    expect(rest.up).toBeCloseTo(0, 6);
    expect(flightOf(20, 1, 2)).toEqual(rest);
  });
  it('a light fall raises dust only; a hard one cracks the floor and throws stones; the dust goes, the rest stays', () => {
    const ruin = new FightRuin();
    ruin.show({ ruins: [one({ power: 0.15, age: 0.1 })] }, camera);
    const [cracks, dust, stones] = counts(ruin);
    expect([cracks, stones]).toEqual([0, 0]);
    expect(dust).toBeGreaterThan(0);
    ruin.show({ ruins: [one()] }, camera);
    expect(counts(ruin).map((n) => n > 0)).toEqual([true, false, true, false]);
    ruin.dispose();
  });
  it('is the same picture for the same state, whatever was shown before', () => {
    const ruin = new FightRuin();
    const state = { ruins: [one({ age: 0.2 }), one({ x: -1, seed: 0.7 })], heaps: [[], [0.3]] as const };
    ruin.show(state, camera);
    const first = places(ruin);
    ruin.show({ ruins: [], heaps: [[1, 2, 3], []] }, camera);
    ruin.show(state, camera);
    expect(places(ruin)).toBe(first);
    ruin.dispose();
  });
  it('a heap stands, loses its top at each blow, and is down after three; nothing of it goes through the floor', () => {
    const ruin = new FightRuin();
    const heap = ruin.group.children[3] as InstancedMesh;
    const [m, at] = [new Matrix4(), new Vector3()];
    const high = (ages: readonly number[]): number => {
      ruin.show({ heaps: [[], ages] }, camera);
      const ys = Array.from({ length: heap.count / 2 }, (_, i) => (heap.getMatrixAt(heap.count / 2 + i, m), at.setFromMatrixPosition(m).y));
      expect(Math.min(...ys)).toBeGreaterThan(0);
      return Math.max(...ys);
    };
    const tops = [[], [9], [9, 9], [9, 9, 9]].map(high);
    for (let i = 1; i < 4; i++) expect(tops[i]!).toBeLessThan(tops[i - 1]!);
    for (const name of ['feo', 'ondin']) ruin.fit(2, [0.02, 0.02, 0.03], name);
    expect(heap.geometry.getAttribute('color')).toBeUndefined();
    ruin.dispose();
  });
});

describe('a loose joint', () => {
  it('waits, swings, and comes to rest', () => {
    const loose = { late: 0.1, pace: 2 };
    expect(swingOf(loose, 0.05, 5)).toBe(0);
    expect(swingOf(loose, 0.2, 5)).toBeGreaterThan(0.3);
    expect(Math.abs(swingOf(loose, 2, 5))).toBeLessThan(0.001);
  });
});

describe('the reel of the short moves', () => {
  it('leaves out what is not told right, and is nothing without its marks', () => {
    expect(toldClips({ clips: [{ name: 'a', first: 0, rows: 4 }, { name: 'b', first: -1, rows: 4 }, { first: 0, rows: 4 }, null] }).map((c) => c.name)).toEqual(['a']);
    expect(toldClips(undefined)).toEqual([]);
    expect(cutReel({ userData: {}, tracks: [] } as never)).toBeNull();
  });
});
