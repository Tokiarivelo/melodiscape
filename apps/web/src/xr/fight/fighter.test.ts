import { AnimationClip, Bone, BufferGeometry, Float32BufferAttribute, Group, MeshStandardMaterial, NumberKeyframeTrack, Skeleton, SkinnedMesh, Texture, Uint16BufferAttribute, VectorKeyframeTrack } from 'three';
import type { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { describe, expect, it, vi } from 'vitest';
import type { FighterState } from '../../engine/duel/types';
import { Fighter } from './fighter';
import { fightQuality, parseGrade } from './fight-quality';

/** A figure of one bone, two high, that goes up in its move and comes back in its guard. */
function file() {
  const root = new Group();
  const body = Object.assign(new Bone(), { name: 'body' });
  const skeleton = new Skeleton([body]);
  root.add(body);
  const picture = new Texture();
  const meshes = [0, 1, 2].map((i) => {
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new Float32BufferAttribute([0, 0, 0, 1, 0, 0, 0, 2, 0], 3));
    geometry.setAttribute('skinIndex', new Uint16BufferAttribute(new Uint16Array(12), 4));
    geometry.setAttribute('skinWeight', new Float32BufferAttribute([1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0], 4));
    geometry.setIndex([0, 1, 2]);
    const mesh = new SkinnedMesh(geometry, new MeshStandardMaterial({ map: picture }));
    mesh.name = `fight_body_${i}`;
    root.add(mesh);
    mesh.bind(skeleton);
    return mesh;
  });
  root.userData = { fight: { version: 1, ranges: {} } };
  const clip = (name: string, high: number, extras: Record<string, unknown>) =>
    Object.assign(new AnimationClip(name, 1, [new VectorKeyframeTrack('body.position', [0, 1], [0, 0, 0, 0, high, 0]), new NumberKeyframeTrack('body.position[x]', [0, 1], [0, 0])].slice(0, 1)), { userData: extras });
  const animations = [clip('idle', 0, { kind: 'idle' }), clip('combo', 1, { kind: 'attack', foe: [18, 0.68], active: [[0.4, 0.6]], events: [{ t: 0.5, power: 0.9, kind: 'impact' }] })];
  return { scene: root, animations, meshes, skeleton, picture };
}
const loaderOf = (made: unknown): GLTFLoader => ({ loadAsync: async () => made }) as unknown as GLTFLoader;
const state = (more: Partial<FighterState>): FighterState => ({ move: 'idle', t: 0, from: null, mix: 1, x: 0, y: 0, turn: 0, ...more });

describe('Fighter', () => {
  it('plays the short moves of another file on its own bones, in the air too; without them it does not come', async () => {
    const made = file();
    // A guard of one second after half a second of something else.
    const rows = Array.from({ length: 47 }, (_, i) => i);
    const track = new VectorKeyframeTrack('body.position', rows.map((i) => i / 30), rows.flatMap((i) => [0, i < 16 ? 9 : (0.5 * (i - 16)) / 30, 0]));
    const guard = Object.assign(new AnimationClip('reel', -1, [track]), { userData: { clips: [{ name: 'other', first: 0, rows: 16 }, { name: 'guard', first: 16, rows: 31, kind: 'attack' }] } });
    const loader = { loadAsync: async (url: string) => (url === 'moves' ? { scene: new Group(), animations: [guard] } : made) } as unknown as GLTFLoader;
    const one = (await Fighter.load('x', 0, loader, fightQuality('weak'), 'moves'))!;
    expect(one.great).toEqual(['idle', 'combo']);
    expect(one.facts.moves.map((m) => m.name)).toEqual(['idle', 'combo', 'other', 'guard']);
    one.show(state({ move: 'guard', t: 1 }), 2);
    const low = one.over.y;
    one.show(state({ move: 'guard', t: 1, y: 0.4 }), 2);
    expect(one.over.y - low).toBeCloseTo(0.8, 5);
    one.dispose();
    const lost = { loadAsync: (url: string) => (url === 'moves' ? Promise.reject(new Error('offline')) : Promise.resolve(file())) } as unknown as GLTFLoader;
    expect(await Fighter.load('x', 0, lost, fightQuality('weak'), 'moves')).toBeNull();
  });

  it('reads what the marks say of the moves', async () => {
    const one = (await Fighter.load('x', 0, loaderOf(file()), fightQuality('fair')))!;
    expect(one.height).toBe(2);
    expect(one.facts.moves[1]).toMatchObject({ name: 'combo', kind: 'attack', seconds: 1, foe: { azimuth: 18, distance: 0.68 }, reactions: [{ t: 0.5, move: 'down' }] });
    expect(one.facts.moves[1]!.blows[0]!.t).toBeCloseTo(0.56, 5);
  });

  it('draws the state and nothing else, whatever was shown before', async () => {
    const made = file();
    const one = (await Fighter.load('x', 0, loaderOf(made), fightQuality('weak')))!;
    const high = (s: FighterState): number => {
      one.show(s, 2);
      return made.skeleton.bones[0]!.position.y;
    };
    expect(high(state({ move: 'combo', t: 0.5 }))).toBeCloseTo(0.5, 5);
    expect(high(state({}))).toBeCloseTo(0, 5);
    expect(high(state({ from: { move: 'combo', t: 1 }, mix: 0.25 }))).toBeCloseTo(0.75, 5);
    expect(high(state({ move: 'combo', t: 0.5 }))).toBeCloseTo(0.5, 5);
    expect(high(state({ move: 'unknown' }))).toBeCloseTo(0, 5);
    one.show(state({ x: -0.5, turn: 90 }), 2);
    expect(one.holder.position.x).toBe(-1);
    expect(one.holder.rotation.y).toBeCloseTo(Math.PI / 2, 5);
  });

  it('keeps one level, without shadows on a slow device, and gives everything back', async () => {
    const made = file();
    const one = (await Fighter.load('x', 0, loaderOf(made), fightQuality('weak')))!;
    expect(made.scene.children.filter((c) => c.name.startsWith('fight_body')).map((c) => [c.name, c.castShadow])).toEqual([['fight_body_1', false]]);
    expect(one.pictures()).toEqual([made.picture]);
    const gone = [vi.spyOn(made.meshes[1]!.geometry, 'dispose'), vi.spyOn(made.picture, 'dispose'), vi.spyOn(made.skeleton, 'dispose')];
    one.dispose();
    for (const spy of gone) expect(spy).toHaveBeenCalled();
  });

  it('refuses a file that is no fight version, and one that cannot be read', async () => {
    const other = file();
    other.scene.userData = {};
    expect(await Fighter.load('x', 0, loaderOf(other), fightQuality('fair'))).toBeNull();
    expect(await Fighter.load('x', 0, { loadAsync: () => Promise.reject(new Error('offline')) } as unknown as GLTFLoader, fightQuality('fair'))).toBeNull();
  });
});

describe('fightQuality', () => {
  it('asks less of a slower device', () => {
    const [weak, fair, strong] = (['weak', 'fair', 'strong'] as const).map(fightQuality);
    expect(weak!.level).toBeGreaterThanOrEqual(fair!.level);
    expect(fair!.level).toBeGreaterThan(strong!.level);
    expect(weak!.lamps + weak!.shadows).toBe(0);
    expect(strong!.shadows).toBeGreaterThan(fair!.shadows);
  });

  it('reads a grade from an address and refuses the rest', () => {
    expect(['weak', 'fair', 'strong', 'best', '', null].map(parseGrade)).toEqual(['weak', 'fair', 'strong', null, null, null]);
  });
});
