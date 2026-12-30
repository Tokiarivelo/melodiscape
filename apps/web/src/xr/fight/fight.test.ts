import { AnimationClip, Bone, BufferGeometry, Float32BufferAttribute, Group, Mesh, MeshBasicMaterial, PointLight, Skeleton, SkinnedMesh, Uint16BufferAttribute, type ShaderMaterial } from 'three';
import { describe, expect, it } from 'vitest';
import { FightEffects } from './fight-effects';
import { fightParts, keepLevel, readFight } from './fight-file';

const TOLD = { fight: { version: 1, effects: 1791, ranges: { matter: { combo: [0, 1] }, light: { combo: [0, 1], power_1: [1, 2] } } } };

function skinned(name: string, bones: Bone[], triangles: number): SkinnedMesh {
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(new Float32Array(9 * triangles), 3));
  geometry.setAttribute('skinIndex', new Uint16BufferAttribute(new Uint16Array(12 * triangles), 4));
  geometry.setAttribute('skinWeight', new Float32BufferAttribute(new Float32Array(12 * triangles), 4));
  geometry.setIndex([...Array(3 * triangles).keys()]);
  const mesh = new SkinnedMesh(geometry, new MeshBasicMaterial());
  mesh.name = name;
  mesh.bind(new Skeleton(bones));
  return mesh;
}

function figure() {
  const root = new Group();
  const bones = ['fx_combo_0', 'fx_power_1_0', 'fx_power_1_1', 'fx_power_10_0'].map((name) => Object.assign(new Bone(), { name }));
  const body = [0, 1, 2].map((i) => skinned(`fight_body_${i}`, [new Bone()], 1));
  const face = new Mesh(new BufferGeometry(), new MeshBasicMaterial());
  face.name = 'fight_face';
  root.add(...bones, ...body, face, skinned('fight_plinth', [new Bone()], 1), skinned('fx_matter', bones, 1), skinned('fx_light', bones, 3));
  root.userData = TOLD;
  return { root, bones };
}

const clip = (name: string, extras: Record<string, unknown>): AnimationClip => Object.assign(new AnimationClip(name, 1, []), { userData: extras });

describe('readFight', () => {
  it('reads the marks of a fight version and refuses any other file', () => {
    const told = readFight(TOLD)!;
    expect(told.effects).toBe(1791);
    expect(told.ranges.light.get('power_1')).toEqual([1, 2]);
    for (const other of [undefined, null, {}, { fight: null }, { fight: { version: 2 } }, { set: {} }]) expect(readFight(other)).toBeNull();
  });

  it('leaves out a malformed range', () => {
    const told = readFight({ fight: { version: 1, ranges: { light: { a: [0, 2], b: [-1, 2], c: [0.5, 1], d: 'no', e: [1] } } } })!;
    expect([...told.ranges.light.keys()]).toEqual(['a']);
    expect(told.ranges.matter.size).toBe(0);
  });
});

describe('fightParts', () => {
  it('finds the levels, the plinth, the face and the store', () => {
    const parts = fightParts(figure().root)!;
    expect(parts.levels.map((m) => m.name)).toEqual(['fight_body_0', 'fight_body_1', 'fight_body_2']);
    expect([parts.plinth?.name, parts.face?.name, parts.store.matter?.name, parts.store.light?.name]).toEqual(['fight_plinth', 'fight_face', 'fx_matter', 'fx_light']);
    expect(fightParts(new Group())).toBeNull();
  });

  it('keeps one level in the figure, the nearest to the one asked', () => {
    const { root } = figure();
    const parts = fightParts(root)!;
    expect(keepLevel(parts, 9)).toBe(2);
    expect(root.children.filter((c) => c.name.startsWith('fight_body')).map((c) => c.name)).toEqual(['fight_body_2']);
  });
});

describe('FightEffects', () => {
  const made = (lamps?: number) => {
    const { root, bones } = figure();
    const parts = fightParts(root)!;
    const lamp = { color: [1, 0.5, 0], keys: [[0, 0, 1, 0, 1], [1, 0, 1, 0, 1]] };
    const clips = [clip('idle', {}), clip('combo', {}), clip('power_1', { fade: { fx_power_1_0: [[0, 0], [1, 1]] }, draw: { fx_power_1_1: [[0, -1, 0], [1, 0, 1]] }, lights: [lamp], dark: [[0, 0], [1, 0.8]] }), clip('power_10', {})];
    const effects = new FightEffects(root, parts, readFight(root.userData)!, clips, 2, lamps);
    const table = (parts.store.light!.material as unknown as ShaderMaterial).uniforms.uMarks!.value.image.data as Float32Array;
    return { root, bones, parts, effects, row: (bone: number) => [...table.slice(4 * bone, 4 * bone + 3)] };
  };

  it('draws the range of the move that is played, and nothing between two moves', () => {
    const { parts, effects } = made();
    effects.show('power_1', 0.5);
    expect([parts.store.light!.visible, parts.store.matter!.visible]).toEqual([true, false]);
    expect(parts.store.light!.geometry.drawRange).toEqual({ start: 3, count: 6 });
    effects.show('combo', 0.5);
    expect([parts.store.light!.visible, parts.store.matter!.visible]).toEqual([true, true]);
    for (const none of [null, 'idle', 'unknown']) {
      effects.show(none, 0.5);
      expect([parts.store.light!.visible, parts.store.matter!.visible]).toEqual([false, false]);
    }
  });

  it('writes the fade and the span of each effect in the row of its bone, and wipes them when the move changes', () => {
    const { bones, effects, row } = made();
    expect(effects.show('power_1', 0.5)).toBeCloseTo(0.4);
    expect(row(1)).toEqual([0.5, -1, 2]);
    expect(row(2)).toEqual([1, -0.5, 0.5]);
    expect(row(3)[0]).toBe(0);
    bones[2]!.scale.setScalar(0);
    effects.show('power_1', 0.5);
    expect(row(2)[0]).toBe(0);
    effects.show('combo', 0.5);
    expect([row(0)[0], row(1)[0], row(2)[0]]).toEqual([1, 0, 0]);
  });

  it('gives the same table for the same move and time, whatever came before', () => {
    const { effects, row } = made();
    effects.show('power_1', 0.25);
    const first = [0, 1, 2, 3].map(row);
    effects.show('combo', 0.9);
    effects.show('power_1', 0.25);
    expect([0, 1, 2, 3].map(row)).toEqual(first);
  });

  it('lights no more lamps than asked, and takes everything away', () => {
    const lamps = (root: Group) => root.children.filter((node) => (node as PointLight).isPointLight);
    expect(lamps(made(0).root)).toHaveLength(0);
    const { root, effects } = made(1);
    expect(lamps(root)).toHaveLength(1);
    effects.dispose();
    expect(lamps(root)).toHaveLength(0);
  });
});
