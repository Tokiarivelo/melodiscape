import { AnimationClip, BoxGeometry, Group, Mesh, MeshStandardMaterial, NumberKeyframeTrack, SphereGeometry, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { CHIBI_LENGTH, CHIBI_STAGES, makingPlan } from '../../engine/making/plan';
import { ChibiGenesis } from './genesis';
import { apart, restOf, scatter } from './rest';
import { factsOf } from './run-time';
import { aimed, FALL } from './sprays';

const beats = Array.from({ length: 200 }, (_, i) => i / 2);
const notes = beats.map((onset, i) => ({ onset, duration: 0.3, pitch: 50 + (i % 30), velocity: 0.7, stem: 'other' }));
const plan = makingPlan({ durationSec: 100, beats, downbeats: beats.filter((_, i) => i % 4 === 0), notes, sections: [] } as never, CHIBI_STAGES, CHIBI_LENGTH);

function figure(): { holder: Group; meshes: Mesh[] } {
  const holder = new Group();
  const part = (name: string, geometry: BoxGeometry | SphereGeometry, y: number): Mesh => {
    const mesh = new Mesh(geometry, new MeshStandardMaterial());
    mesh.name = name;
    mesh.position.y = y;
    holder.add(mesh);
    return mesh;
  };
  const meshes = [part('skin_plinth', new BoxGeometry(1, 0.1, 1), 0.05), part('skin_tunic', new BoxGeometry(0.6, 0.9, 0.4, 6, 6, 6), 0.55), part('skin_head', new SphereGeometry(0.5, 24, 16), 1.5), part('face_eye_l', new SphereGeometry(0.05, 8, 8), 1.5)];
  return { holder, meshes };
}

describe('points of a figure', () => {
  it('are spread by surface and kept apart', () => {
    const { holder, meshes } = figure();
    holder.updateMatrixWorld(true);
    const large = meshes.slice(1, 3).map((mesh) => ({ mesh, rest: restOf(mesh, holder, 2) }));
    let n = 0;
    const all = scatter(large, 600, () => (n = (n + 0.618034) % 1));
    expect(all).toHaveLength(600);
    for (const { p } of all) expect(p.y).toBeGreaterThan(0.04);
    const few = apart(all, 20);
    const gaps = few.flatMap((a, i) => few.slice(i + 1).map((b) => a.p.distanceTo(b.p)));
    expect(Math.min(...gaps)).toBeGreaterThan(0.08);
  });
});

describe('ChibiGenesis', () => {
  it('gives every point its times in the order of the chapters, lends its matter and gives it back', () => {
    const { holder, meshes } = figure();
    const own = meshes.map((m) => m.material);
    const genesis = new ChibiGenesis({ meshes, holder, height: 2, plan, time: { value: 0 }, air: { value: 0 } });
    genesis.lend();
    expect(meshes.every((m, i) => m.material !== own[i])).toBe(true);
    const when = meshes[1]!.geometry.attributes.aWhen!;
    for (let i = 0; i < when.count; i++) {
      const times = [when.getX(i), when.getY(i), when.getZ(i), when.getW(i)];
      expect([...times].sort((a, b) => a - b)).toEqual(times);
      expect(times[3]).toBeLessThan(plan.madeAt);
    }
    for (let t = 0; t < plan.madeAt; t += 0.7) {
      genesis.update(t);
      const at = genesis.workAt(t, new Vector3());
      expect(Number.isFinite(at.x + at.y + at.z)).toBe(true);
      expect(at.length()).toBeLessThan(1.6);
    }
    genesis.release();
    expect(meshes.map((m) => m.material)).toEqual(own);
    genesis.dispose();
    expect(meshes[1]!.geometry.attributes.aWhen).toBeUndefined();
  });
});

it('aims a thrown thing at its place', () => {
  const [from, to] = [new Vector3(1, 0.4, 0), new Vector3(0, 1, 0.2)];
  const speed = aimed(from, to, 0.7, new Vector3());
  const end = from.clone().addScaledVector(speed, 0.7).add(new Vector3(0, -0.5 * FALL * 0.49, 0));
  expect(end.distanceTo(to)).toBeLessThan(1e-6);
});

it('counts the stops of a move in its time', () => {
  const clip = new AnimationClip('combo', 2, [new NumberKeyframeTrack('.x', [0, 2], [0, 1])]);
  clip.userData = { kind: 'attack', events: [{ t: 0.5, power: 0.6 }, { t: 1, power: 0.7 }] };
  const facts = factsOf({ name: 'combo', kind: 'attack', title: '', titleFr: '', seconds: 2 }, clip, false);
  expect(facts.seconds).toBeGreaterThan(2.1);
  expect(facts.first).toBeCloseTo(0.55, 1);
  expect(facts.last!).toBeGreaterThan(facts.first! + 0.5);
});
