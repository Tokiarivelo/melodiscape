import { Bone, BoxGeometry, Float32BufferAttribute, Group, Mesh, MeshBasicMaterial, Skeleton, SkinnedMesh, Uint16BufferAttribute } from 'three';
import { describe, expect, it } from 'vitest';
import { ChibiGround, letDown } from './chibi-ground';

/** A plinth 0.05 high carried by `carrier`, and two feet standing on it. */
function figure(carrier: string) {
  const root = new Group();
  const joints = [carrier, 'foot_l', 'foot_r'].map((name) => Object.assign(new Bone(), { name }));
  joints[1]!.position.set(0.1, 0.08, 0);
  joints[2]!.position.set(-0.1, 0.08, 0);
  const box = new BoxGeometry(0.4, 0.05, 0.4).translate(0, 0.025, 0);
  const n = box.attributes.position!.count;
  box.setAttribute('skinIndex', new Uint16BufferAttribute(new Array(n * 4).fill(0), 4));
  box.setAttribute('skinWeight', new Float32BufferAttribute(Array.from({ length: n * 4 }, (_, i) => (i % 4 === 0 ? 1 : 0)), 4));
  const plinth = new SkinnedMesh(box, new MeshBasicMaterial());
  plinth.name = 'skin_plinth';
  const body = Object.assign(new Mesh(new BoxGeometry(), new MeshBasicMaterial()), { name: 'skin_body' });
  root.add(...joints, plinth, body);
  root.updateMatrixWorld(true);
  plinth.bind(new Skeleton(joints));
  return { root, joints, plinth, body };
}

describe('letDown', () => {
  it('takes the whole plinth away under a figure that stands or jumps', () => {
    expect(letDown([0, 0.3], 0.05)).toBeCloseTo(0.05);
    expect(letDown([0.2, 0.3], 0.05)).toBeCloseTo(0.05);
  });
  it('leaves a foot already on the floor where it is', () => {
    expect(letDown([-0.05, 0.1], 0.05)).toBeCloseTo(0);
    expect(letDown([-0.2, 0], 0.05)).toBe(0);
  });
});

describe('ChibiGround', () => {
  it('hides the plinth and puts the feet on the floor', () => {
    const { root, plinth, body } = figure('root');
    const ground = new ChibiGround(root, 1);
    expect(ground.step).toBeCloseTo(0.05);
    expect(ground.update()).toBeCloseTo(0.05);
    expect(plinth.visible).toBe(false);
    expect(body.visible).toBe(true);
  });
  it('keeps the plinth while the figure is made', () => {
    const { root, plinth } = figure('root');
    const ground = new ChibiGround(root, 1);
    ground.standing = true;
    expect(ground.update()).toBe(0);
    expect(plinth.visible).toBe(true);
  });
  it('shows a plinth that a move throws, wherever the figure stands', () => {
    const { root, joints, plinth } = figure('record');
    const ground = new ChibiGround(root, 1);
    root.position.set(3, -0.05, 1);
    root.updateMatrixWorld(true);
    ground.update();
    expect(plinth.visible).toBe(false);
    joints[0]!.position.set(0, 0.6, 0.4);
    root.updateMatrixWorld(true);
    ground.update();
    expect(plinth.visible).toBe(true);
  });
  it('reads only the points the plinth draws when it shares the table of the body', () => {
    const { root, plinth } = figure('record');
    const { position, skinIndex, skinWeight } = plinth.geometry.attributes;
    const more = position!.count;
    // Three points of the body before and after those of the plinth, carried by another joint and far above it.
    const around = (values: ArrayLike<number>, size: number, row: number[]) => [...Array(3).fill(row).flat(), ...Array.from(values), ...Array(3).fill(row).flat()].slice(0, (more + 6) * size);
    plinth.geometry.setAttribute('position', new Float32BufferAttribute(around(position!.array, 3, [0, 0.9, 0]), 3));
    plinth.geometry.setAttribute('skinIndex', new Uint16BufferAttribute(around(skinIndex!.array, 4, [1, 0, 0, 0]), 4));
    plinth.geometry.setAttribute('skinWeight', new Float32BufferAttribute(around(skinWeight!.array, 4, [1, 0, 0, 0]), 4));
    plinth.geometry.setIndex([...plinth.geometry.index!.array].map((i) => i + 3));
    const ground = new ChibiGround(root, 1);
    expect(ground.step).toBeCloseTo(0.05);
    root.getObjectByName('record')!.position.set(0, 0.6, 0.4);
    root.updateMatrixWorld(true);
    ground.update();
    expect(plinth.visible).toBe(true);
  });
  it('asks nothing of a figure without a plinth', () => {
    const root = new Group();
    expect(new ChibiGround(root, 1).update()).toBe(0);
  });
});
