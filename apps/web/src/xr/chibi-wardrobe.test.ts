import { Bone, BufferGeometry, Color, Float32BufferAttribute, Group, Matrix4, Mesh, MeshBasicMaterial, Quaternion, Skeleton, SkinnedMesh, Uint16BufferAttribute, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { bodyWarps, ChibiWardrobe, dyedOf, levelOf, mainColour, radiusAt, repaint, sharedJoint, type BodyFit, type Wear } from './chibi-wardrobe';

const PARENTS: BodyFit['parents'] = { root: null, mover: 'root', body: 'mover', spine: 'body', chest: 'spine', head: 'chest', cape: 'chest', arm_r: 'chest', fore_r: 'arm_r', hand_r: 'fore_r', arm_l: 'chest', fore_l: 'arm_l', hand_l: 'fore_l', thigh_r: 'body', shin_r: 'thigh_r', foot_r: 'shin_r', thigh_l: 'body', shin_l: 'thigh_l', foot_l: 'shin_l' };

/** A stick figure `k` times the first one, its arms `drop` lower at the hand. */
function body(k = 1, drop = 0): BodyFit {
  const joints: Record<string, [number, number, number]> = { root: [0, 0, 0], mover: [0, 0, 0], body: [0, 0.3, 0], spine: [0, 0.38, 0], chest: [0, 0.46, 0], head: [0, 0.6, 0], cape: [0, 0.55, -0.1] };
  for (const [s, x] of [['r', -1], ['l', 1]] as const) {
    joints[`arm_${s}`] = [0.12 * x, 0.54, 0];
    joints[`fore_${s}`] = [0.2 * x, 0.48 - drop, 0];
    joints[`hand_${s}`] = [0.28 * x, 0.42 - 2 * drop, 0];
    joints[`thigh_${s}`] = [0.06 * x, 0.27, 0];
    joints[`shin_${s}`] = [0.06 * x, 0.16, 0];
    joints[`foot_${s}`] = [0.06 * x, 0.06, 0];
  }
  const tips = Object.fromEntries(Object.entries(joints).map(([n, [x, y, z]]) => [n, [x * 1.2, y - 0.04, z]])) as BodyFit['tips'];
  const scale = (o: BodyFit['joints']) => Object.fromEntries(Object.entries(o).map(([n, p]) => [n, p.map((c) => c * k) as [number, number, number]]));
  const box = { x: 0, w: 0.15 * k, back: -0.15 * k, front: 0.15 * k, eye: 0.7 * k, top: 0.9 * k };
  return { joints: scale(joints), tips: scale(tips), parents: PARENTS, floor: 0, trunk: [[0.28, 0.1, 0.08, 0], [0.46, 0.12, 0.09, 0], [0.58, 0.05, 0.05, 0]].map((r) => r.map((c) => c * k)) as unknown as BodyFit['trunk'], arm: 0.04 * k, leg: 0.05 * k, skull: box, crown: box, shell: { lowest: -30, rows: [[0.1 * k, 0.1 * k], [0.2 * k, 0.2 * k]] } };
}

const wearOf = (who: string, fit: BodyFit, over: Partial<Wear> = {}): Wear => ({
  who, fit, closed: { finger_r: [0, 0, 1, 0] }, skin: [0.8, 0.5, 0.3], hair: [0.1, 0.05, 0.02], bald: false, hand: { r: [0.8, 0.5, 0.3], l: [0.8, 0.5, 0.3] }, gloved: '', skinParts: [], shared: {},
  grips: { r: { at: fit.joints.hand_r!, up: [0, 1, 0], out: [1, 0, 0] } },
  slots: { hat: { title: 'Hat', titleFr: 'Chapeau', parts: ['hat'] }, prop_r: { title: 'Lamp', titleFr: 'Lampe', parts: ['lamp'], hold: 'hang', way: [0, -1, 0] } },
  ...over,
});

/** A figure of one-triangle parts. */
function figure(fit: BodyFit, parts: Record<string, string>): Group {
  const root = new Group();
  const names = [...Object.keys(fit.joints), 'finger_r'];
  const at = (n: string): Vector3 => new Vector3(...(fit.joints[n] ?? fit.joints.hand_r!));
  const bones = new Map(names.map((n) => [n, Object.assign(new Bone(), { name: n })]));
  for (const n of names) {
    const up = n === 'finger_r' ? 'hand_r' : PARENTS[n];
    (up ? bones.get(up)! : root).add(bones.get(n)!);
    bones.get(n)!.position.copy(at(n)).sub(up ? at(up) : new Vector3());
  }
  const skeleton = new Skeleton([...bones.values()], names.map((n) => new Matrix4().makeTranslation(at(n).negate())));
  for (const [part, joint] of Object.entries(parts)) {
    const p = at(joint);
    const g = new BufferGeometry();
    g.setAttribute('position', new Float32BufferAttribute([p.x, p.y, p.z, p.x + 0.01, p.y, p.z, p.x, p.y + 0.02, p.z], 3));
    g.setAttribute('normal', new Float32BufferAttribute([0, 0, 1, 0, 0, 1, 0, 0, 1], 3));
    g.setAttribute('color', new Float32BufferAttribute([0.5, 0.1, 0.1, 1, 0.5, 0.1, 0.1, 1, 0.5, 0.1, 0.1, 1], 4));
    g.setAttribute('skinIndex', new Uint16BufferAttribute([0, 1, 2].flatMap(() => [names.indexOf(joint), 0, 0, 0]), 4));
    g.setAttribute('skinWeight', new Float32BufferAttribute([0, 1, 2].flatMap(() => [1, 0, 0, 0]), 4));
    const mesh = new SkinnedMesh(g, new MeshBasicMaterial());
    mesh.name = `skin_${part}`;
    root.add(mesh);
    mesh.bind(skeleton, new Matrix4());
  }
  root.updateMatrixWorld(true);
  return root;
}

describe('from one body to another', () => {
  it('keeps the heights of joints, and goes on past the ends', () => {
    expect(levelOf(0.5, [0, 0.5, 1], [0, 0.7, 1])).toBeCloseTo(0.7);
    expect(levelOf(-0.1, [0, 0.5, 1], [0.2, 0.7, 1])).toBeCloseTo(0.1);
    expect(levelOf(1.1, [0, 0.5, 1], [0, 1, 2])).toBeCloseTo(2.2);
  });

  it('puts every joint of one body on the same joint of the other', () => {
    const [a, b] = [body(1), body(1.4, 0.03)];
    const warps = bodyWarps(a, b);
    for (const name of ['arm_r', 'fore_l', 'hand_r', 'thigh_l', 'shin_r', 'foot_l']) {
      const p = warps.get(name)!.move(new Vector3(...a.joints[name]!), new Vector3());
      expect(p.distanceTo(new Vector3(...b.joints[name]!)), name).toBeLessThan(1e-6);
    }
  });

  it('is the identity on the same body', () => {
    const a = body();
    for (const [name, { move }] of bodyWarps(a, a)) {
      const p = new Vector3(0.05, 0.4, 0.03);
      expect(move(p, new Vector3()).distanceTo(p), name).toBeLessThan(1e-6);
    }
  });

  it('puts the cloth of an armpit and of a hip between the trunk and the limb, when both files have its joints', () => {
    const cloth = (fit: BodyFit): BodyFit => ({ ...fit, joints: { ...fit.joints, cap_r: fit.joints.arm_r!, fall_l: fit.joints.thigh_l!, drop_l: fit.joints.shin_l! } });
    const [a, b] = [body(1), body(1.4, 0.03)];
    const warps = bodyWarps(cloth(a), cloth(b));
    const at = (name: string, p: Vector3): Vector3 => warps.get(name)!.move(p, new Vector3());
    const p = new Vector3(-0.13, 0.5, 0.02);
    expect(at('cap_r', p).distanceTo(at('chest', p).lerp(at('arm_r', p), 0.5))).toBeLessThan(1e-6);
    const q = new Vector3(0.05, 0.2, -0.05);
    expect(at('fall_l', q).distanceTo(at('body', q).lerp(at('thigh_l', q), 0.5))).toBeLessThan(1e-6);
    expect(at('drop_l', q).distanceTo(at('shin_l', q))).toBeLessThan(1e-6);
    expect(bodyWarps(cloth(a), b).has('cap_r')).toBe(false);
  });

  it('hangs an unknown joint on the nearest one both have', () => {
    const known = bodyWarps(body(), body());
    expect(sharedJoint('cape', PARENTS, known)).toBe('chest');
    expect(sharedJoint('arm_r', PARENTS, known)).toBe('arm_r');
    expect(sharedJoint('nowhere', PARENTS, known)).toBe('root');
  });

  it('reads the skull in every direction', () => {
    const shell = { lowest: 0, rows: [[1, 3], [2, 2]] };
    expect(radiusAt(shell, 0, 0)).toBeCloseTo(1);
    expect(radiusAt(shell, 0, 90)).toBeCloseTo(2);
    expect(radiusAt(shell, 0, 270)).toBeCloseTo(2);
    expect(radiusAt(shell, -50, 180)).toBeCloseTo(3);
    expect(radiusAt(shell, 90, 10)).toBeCloseTo(2);
  });
});

describe('colours', () => {
  const cloth = new Float32BufferAttribute([0.5, 0.1, 0.1, 1, 0.25, 0.05, 0.05, 1, 0.5, 0.1, 0.1, 1, 0.8, 0.8, 0.8, 1], 4);

  it('finds the cloth, and repaints it alone with its shadows', () => {
    const main = mainColour([{ colours: cloth, area: Array(cloth.count).fill(1) }]);
    expect(main.r).toBeGreaterThan(main.g * 3);
    const out = repaint(cloth, new Color(0.5, 0.1, 0.1), new Color(0, 0, 0.6));
    expect(out.getZ(0)).toBeCloseTo(0.6, 2);
    expect(out.getZ(1)).toBeCloseTo(0.3, 2);
    expect([out.getX(3), out.getY(3), out.getZ(3)].map((c) => +c.toFixed(2))).toEqual([0.8, 0.8, 0.8]);
  });
});

describe('dyedOf', () => {
  it('measures the cloth by its surface, not by its points', () => {
    // One large yellow triangle, and a small brown strap cut in twenty.
    const at: number[] = [0, 0, 0, 1, 0, 0, 0, 1, 0];
    const dye: number[] = [0.8, 0.6, 0, 0.8, 0.6, 0, 0.8, 0.6, 0];
    for (let i = 0; i < 20; i++) {
      at.push(0, 0, 0, 0.05, 0, 0, 0, 0.05, 0);
      for (let k = 0; k < 3; k++) dye.push(0.3, 0.05, 0.02);
    }
    const strapped = new BufferGeometry().setAttribute('position', new Float32BufferAttribute(at, 3)).setAttribute('color', new Float32BufferAttribute(dye, 3));
    expect(mainColour([dyedOf(new Mesh(strapped))]).g).toBeCloseTo(0.6, 2);
  });
});

describe('ChibiWardrobe', () => {
  const setup = (over: Partial<Wear> = {}) => {
    const mine = body(1);
    const root = figure(mine, { hat: 'head', lamp: 'hand_r', hand_r: 'hand_r' });
    const theirs = body(2, 0.02);
    const pack = { wear: wearOf('other', theirs), root: figure(theirs, { hat: 'head', lamp: 'hand_r' }) };
    return { root, pack, wardrobe: new ChibiWardrobe(root, wearOf('me', mine, over)), count: root.children.length };
  };
  const mesh = (root: Group, name: string): Mesh => root.getObjectByName(`skin_${name}`) as Mesh;

  it('hides the own piece, adds the other, and undoes everything', () => {
    const { root, pack, wardrobe, count } = setup();
    wardrobe.dress({ hat: { from: pack, colour: null } }, null);
    expect(mesh(root, 'hat').visible).toBe(false);
    expect(root.children.length).toBe(count + 1);
    const added = root.children.at(-1) as SkinnedMesh;
    // The hat sat on a head twice as big: it is back to this head's size.
    expect(added.geometry.getAttribute('position').getY(0)).toBeCloseTo(0.6, 2);
    wardrobe.clear();
    expect(mesh(root, 'hat').visible).toBe(true);
    expect(root.children.length).toBe(count);
  });

  it('a lantern hangs whatever the hand does, in a closed hand', () => {
    const { root, pack, wardrobe } = setup();
    wardrobe.dress({ prop_r: { from: pack, colour: null } }, null);
    const hand = root.getObjectByName('hand_r')!;
    hand.quaternion.setFromAxisAngle(new Vector3(0, 0, 1), 1.1);
    wardrobe.update();
    root.updateMatrixWorld(true);
    const held = hand.children.at(-1)!;
    const down = new Vector3(0, -1, 0).applyQuaternion(held.getWorldQuaternion(new Quaternion()));
    expect(down.y).toBeCloseTo(-1, 5);
    const finger = root.getObjectByName('finger_r')!;
    expect(finger.quaternion.z).toBeCloseTo(1);
    wardrobe.clear();
    expect(finger.quaternion.z).toBeCloseTo(0);
  });

  it('lends hair to a skull that has none under its helmet, in its own colour', () => {
    const { root, pack, wardrobe, count } = setup({ bald: true, slots: { hat: { title: '', titleFr: '', parts: ['hat'] } } });
    pack.wear.slots.hair = { title: 'Hair', titleFr: 'Cheveux', parts: ['hat'] };
    wardrobe.dress({ hat: { from: 'none', colour: null } }, pack);
    expect(root.children.length).toBe(count + 1);
    const colour = (root.children.at(-1) as Mesh).geometry.getAttribute('color');
    expect(colour.getX(0)).toBeCloseTo(0.1, 1);
  });

  it('repaints the own piece and gives its colour back', () => {
    const { root, wardrobe } = setup();
    wardrobe.dress({ hat: { from: 'own', colour: '#0000ff' } }, null);
    expect(mesh(root, 'hat').geometry.getAttribute('color').getZ(0)).toBeGreaterThan(0.9);
    wardrobe.dispose();
    expect(mesh(root, 'hat').geometry.getAttribute('color').getX(0)).toBeCloseTo(0.5);
  });
});
