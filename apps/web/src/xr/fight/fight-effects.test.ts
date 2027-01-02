import { AnimationClip, Bone, BufferGeometry, Float32BufferAttribute, FrontSide, Group, Matrix4, Skeleton, SkinnedMesh, Uint16BufferAttribute, type DataTexture, type IUniform, type ShaderMaterial } from 'three';
import { describe, expect, it } from 'vitest';
import { effectOf, FightEffects } from './fight-effects';
import { fightParts, readFight, type FightKind } from './fight-file';

const SPAN = 2;
/** A store: light in one table, a cat of two bones and a stone in the other. */
function file() {
  const root = new Group();
  const bone = (name: string, on: Group | Bone = root) => {
    const made = Object.assign(new Bone(), { name });
    on.add(made);
    return made;
  };
  const skeleton = (bones: Bone[]) => new Skeleton(bones, bones.map(() => new Matrix4().makeScale(SPAN, SPAN, SPAN)));
  const soft = skeleton([bone('fx_power_1_0'), bone('fx_ultimate_0')]);
  const cat = bone('fx_ultimate_12');
  const hard = skeleton([cat, bone('fx_power_1_3'), bone('bone_ultimate_12_hips', cat), bone('bone_ultimate_12_tail0', cat)]);
  const mesh = (kind: FightKind | 'body', bones: Skeleton) => {
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new Float32BufferAttribute(new Float32Array(27), 3));
    geometry.setAttribute('skinIndex', new Uint16BufferAttribute(new Uint16Array(36), 4));
    geometry.setAttribute('skinWeight', new Float32BufferAttribute(new Float32Array(36), 4));
    geometry.setIndex([0, 1, 2, 3, 4, 5, 6, 7, 8]);
    const made = Object.assign(new SkinnedMesh(geometry), { name: kind === 'body' ? 'fight_body_0' : `fx_${kind}` });
    root.add(made);
    made.bind(bones, new Matrix4());
    return made;
  };
  mesh('body', soft);
  const store = { light: mesh('light', soft), ink: mesh('ink', hard), stone: mesh('stone', hard) };
  const told = readFight({ fight: { version: 1, effects: 3, ranges: { light: { power_1: [0, 1], ultimate: [1, 2] }, ink: { ultimate: [0, 3] }, stone: { power_1: [0, 3] } } } })!;
  const clip = (name: string, fade: object) => Object.assign(new AnimationClip(name, 1, []), { userData: { fade } });
  const clips = [clip('power_1', { fx_power_1_3: [[0, 0], [1, 1]] }), clip('ultimate', { fx_ultimate_12: [[0, 1], [1, 0]] })];
  return { root, store, told, clips };
}

describe('effectOf', () => {
  it('finds the effect a bone carries, and leaves an effect as it is', () => {
    expect(effectOf('bone_ultimate_103_hips')).toBe('fx_ultimate_103');
    expect(effectOf('bone_power_1_1_tail0')).toBe('fx_power_1_1');
    expect(effectOf('fx_entrance_2_13')).toBe('fx_entrance_2_13');
  });
});

describe('FightEffects', () => {
  const made = (shadows = false) => {
    const { root, store, told, clips } = file();
    return { store, effects: new FightEffects(root, fightParts(root)!, told, clips, 1, 0, shadows) };
  };

  it('draws what is solid from a table of its own, after that of light and water', () => {
    const { store } = made();
    const [light, ink] = [store.light.material, store.ink.material] as unknown as ShaderMaterial[];
    expect([light!.uniforms.uFirst!.value, ink!.uniforms.uFirst!.value]).toEqual([0, 2]);
    expect(ink!.uniforms.uUnit!.value).toBeCloseTo(SPAN);
    expect([ink!.side, ink!.depthWrite, 'JOINTED' in ink!.defines]).toEqual([FrontSide, true, true]);
    expect([light!.depthWrite, 'JOINTED' in light!.defines]).toEqual([false, false]);
  });

  it('gives every bone of a cat the fade of the cat, and nothing to the other moves', () => {
    const { store, effects } = made();
    const rows = (((store.light.material as unknown as ShaderMaterial).uniforms as Record<string, IUniform<DataTexture>>).uMarks!.value.image.data as Float32Array);
    const fades = () => [0, 1, 2, 3, 4, 5].map((bone) => rows[4 * bone]);
    effects.show('ultimate', 0.5);
    expect(fades()).toEqual([0, 1, 0.5, 0, 0.5, 0.5]);
    expect([store.light.visible, store.ink.visible, store.stone.visible]).toEqual([true, true, false]);
    effects.show('power_1', 0.25);
    expect(fades()).toEqual([1, 0, 0, 0.25, 0, 0]);
    expect([store.ink.visible, store.stone.visible]).toEqual([false, true]);
    effects.show(null, 0);
    expect([store.light.visible, store.ink.visible, store.stone.visible]).toEqual([false, false, false]);
  });

  it('lets a stone throw a shadow where the stage has some', () => {
    expect(made(true).store.stone.castShadow).toBe(true);
    expect(made(true).store.ink.castShadow).toBe(false);
    expect(made(false).store.stone.castShadow).toBe(false);
  });
});
