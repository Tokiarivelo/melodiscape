import { AnimationClip, BufferGeometry, DoubleSide, Float32BufferAttribute, FrontSide, Group, Mesh, MeshBasicMaterial, PointLight, ShaderMaterial, type MeshStandardMaterial } from 'three';
import { describe, expect, it } from 'vitest';
import { ChibiEffects, MAX_LAMPS, readMarks, valueAt } from './chibi-effects';

function clip(name: string, extras: Record<string, unknown>): AnimationClip {
  const made = new AnimationClip(name, 1, []);
  made.userData = extras;
  return made;
}

function shape(name: string, marked = true): Mesh {
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute([0, 0, 0, 1, 0, 0, 0, 1, 0], 3));
  if (marked) for (const key of ['_look', '_flow']) geometry.setAttribute(key, new Float32BufferAttribute(new Float32Array(12), 4));
  const mesh = new Mesh(geometry, new MeshBasicMaterial());
  mesh.name = name;
  return mesh;
}

const lamp = (strength: number) => ({ color: [1, 0.5, 0], keys: [[0, 0, 1, 0, 0], [0.5, 0, 1, 2, strength], [1, 0, 1, 0, 0]] });

function stage(extras: Record<string, unknown>) {
  const root = new Group();
  const bolt = shape('fx_power_1_0');
  const other = shape('fx_power_10_0');
  const body = shape('skin_head');
  root.add(bolt, other, body);
  const effects = new ChibiEffects(root, [clip('power_1', extras)], 2);
  const lamps = root.children.filter((node): node is PointLight => (node as PointLight).isPointLight);
  return { root, bolt, other, body, effects, lamps };
}

describe('valueAt', () => {
  it('goes straight between two rows and stays still outside them', () => {
    const rows = [[1, 0], [2, 10], [2, 4], [3, 6]];
    expect([0, 1.5, 2, 2.5, 9].map((t) => valueAt(rows, t))).toEqual([0, 5, 4, 5, 6]);
    expect(valueAt([], 1)).toBe(0);
  });
});

describe('readMarks', () => {
  it('leaves out what is malformed', () => {
    const marks = readMarks(clip('x', { fade: { a: [[0, 1]], b: [[1, 0], [0, 1]], c: 'no' }, draw: 3, lights: [lamp(1), null, { color: [1], keys: [[0, 0, 0, 0, 1]] }], dark: [[0, 'x']] }));
    expect([...marks.fade.keys()]).toEqual(['a']);
    expect(marks.draw.size).toBe(0);
    expect(marks.lamps).toHaveLength(1);
    expect(marks.dark).toEqual([]);
  });
});

describe('ChibiEffects', () => {
  it('gives rooted stone a real material, lit and shadowed by the stage', () => {
    const stone = shape('fx_power_1_0');
    const cloud = shape('fx_power_1_1');
    stone.geometry.setAttribute('_look', new Float32BufferAttribute([0, 1, 0.1, 1, 0, 1, 0.1, 1, 0, 1, 0.1, 1], 4));
    stone.geometry.setAttribute('_flow', new Float32BufferAttribute([0, 0, 0, -0.5, 0, 0, 0, -0.5, 0, 0, 0, -0.5], 4));
    const root = new Group();
    root.add(stone, cloud);
    const effects = new ChibiEffects(root, [clip('power_1', { fade: { fx_power_1_0: [[0, 1], [1, 0]] } })], 2);
    expect((stone.material as unknown as MeshStandardMaterial).isMeshStandardMaterial).toBe(true);
    expect((cloud.material as unknown as ShaderMaterial).isShaderMaterial).toBe(true);
    expect([stone.castShadow, stone.receiveShadow, cloud.castShadow]).toEqual([true, true, false]);
    effects.show('power_1', 0.5);
    expect(stone.visible).toBe(true);
    effects.dispose();
  });

  it('draws a mesh whose points are all inked as a solid body, and any other as light', () => {
    const marked = (name: string, rows: number[][]) => {
      const mesh = shape(name);
      mesh.geometry.setAttribute('_look', new Float32BufferAttribute(rows.flat(), 4));
      return mesh;
    };
    const root = new Group();
    const inked = [0.1, 1, 0.35, 1];
    const dragon = marked('fx_power_1_0', [inked, inked, inked]);
    const glow = marked('fx_power_1_1', [[0, 1, 0, 0], inked, inked]);
    root.add(dragon, glow);
    const effects = new ChibiEffects(root, [clip('power_1', {})], 2);
    const told = [dragon, glow].map((mesh) => mesh.material as ShaderMaterial).map((m) => [m.side, m.depthWrite]);
    expect(told).toEqual([[FrontSide, true], [DoubleSide, false]]);
    expect(dragon.renderOrder).toBeLessThan(glow.renderOrder);
    effects.dispose();
  });

  it('bends an effect that has bones of its own, and keeps shadow off what is painted', () => {
    const { bolt, effects } = stage({});
    const { vertexShader, fragmentShader } = bolt.material as ShaderMaterial;
    const order = ['skinning_pars_vertex', 'void main', 'skinbase_vertex', 'skinnormal_vertex', 'skinning_vertex', 'gl_Position'].map((word) => vertexShader.lastIndexOf(word));
    expect(order.every((at, i) => at > (order[i - 1] ?? -1))).toBe(true);
    expect(fragmentShader).toContain('step(0.5, vFlow.z)');
    effects.dispose();
  });

  it('shows the effects of the move that is played, faded and drawn as the file says', () => {
    const { bolt, other, body, effects } = stage({ fade: { fx_power_1_0: [[0, 0], [1, 1]] }, draw: { fx_power_1_0: [[0, -1, 0], [1, 0, 1]] }, dark: [[0, 0], [1, 0.8]] });
    expect(bolt.visible).toBe(false);
    expect(effects.show('power_1', 0.5)).toBeCloseTo(0.4);
    expect([bolt.visible, other.visible, body.visible]).toEqual([true, false, true]);
    const { uFade, uSpan } = (bolt.material as ShaderMaterial).uniforms;
    expect(uFade!.value).toBeCloseTo(0.5);
    expect(uSpan!.value.toArray()).toEqual([-0.5, 0.5]);
    effects.show('power_1', 0);
    expect(bolt.visible).toBe(false);
    expect(effects.show(null, 0.5)).toBe(0);
    expect(bolt.visible).toBe(false);
  });

  it('always has the same number of lamps and lights the strongest', () => {
    const { effects, lamps } = stage({ lights: [lamp(0.1), lamp(0.9), lamp(0.5), lamp(0.7)] });
    expect(lamps).toHaveLength(MAX_LAMPS);
    effects.show('power_1', 0.5);
    const strong = lamps.map((one) => one.intensity);
    expect(strong[0]! / strong[2]!).toBeCloseTo(0.9 / 0.5);
    expect(lamps[0]!.position.toArray()).toEqual([0, 1, 2]);
    effects.show(null, 0.5);
    expect(lamps.map((one) => one.intensity)).toEqual([0, 0, 0]);
  });

  it('keeps the plain material of an older file and adds no lamp for it', () => {
    const root = new Group();
    const old = shape('fx_combo_0', false);
    root.add(old);
    const effects = new ChibiEffects(root, [clip('combo', {})], 1);
    expect(old.material).toBeInstanceOf(MeshBasicMaterial);
    expect(root.children).toHaveLength(1);
    effects.show('combo', 0);
    expect(old.visible).toBe(true);
  });

  it('takes its lamps away', () => {
    const { root, effects } = stage({ lights: [lamp(1)] });
    effects.dispose();
    expect(root.children).toHaveLength(3);
  });
});
