/**
 * A machine put together in front of us from a file of separate pieces (`scripts/blender/making_kit.py`): each piece flies home on a stroke of the song,
 * screws turn as they go in, then the wheels run on the beats. Where each piece is comes from the time of the song alone (`engine/making/assembly.ts`).
 */
import { Box3, Color, Group, Mesh, Quaternion, Vector3, type IUniform, type Material, type Object3D } from 'three';
import { driveAt, flightAt, machineChapters, openAt, runAt, type Opening, type Run } from '../../engine/making/assembly';
import { strokes } from '../../engine/making/calendar';
import type { MakingPlan } from '../../engine/making/plan';
import type { ForgeStageSpec } from '../../engine/forge/types';
import { isMetal, metal, type MetalName } from './metals';
import { Sprays, type Fleck } from './sprays';

const TAU = Math.PI * 2;
const SPARK = new Color(7, 4.6, 2.2);

/** Something that happens at a place, at a time of the song. */
export interface Mark {
  readonly t: number;
  readonly p: Vector3;
}

/** What a stage needs to know of the thing put together on it. */
export interface Assembly {
  /** In heights of the thing (a wide thing: in shares of its width), its foot at the middle of the floor. */
  readonly group: Group;
  readonly size: Vector3;
  readonly chapters: readonly ForgeStageSpec[];
  /** Where the hands are, in order of time. */
  readonly marks: readonly Mark[];
  /** Gives each piece its time, once the plan of the song is known. */
  learn(plan: MakingPlan, openings: readonly Opening[], air: IUniform<number>): void;
  update(t: number): void;
  /** All in place and shut: the hollows can be drawn. */
  readonly whole: boolean;
  /** Share of the lamps it bears at `t`: white coachwork burns where a dark one is only seen. Nothing: all of them. */
  glare?(t: number): number;
  /** What is worked on at `t`: its middle, and half of its diagonal. Nothing: always the whole. */
  focus?(t: number): { readonly middle: Vector3; readonly reach: number } | null;
  /** Where the camera is round it while it is made, in degrees from the side it ends on (`share` of the making). Nothing: the camera goes round. */
  round?(share: number): number | null;
  dispose(): void;
}

/** Numbers from 0 to 1, always the same ones. */
export function dice(seed: number): () => number {
  let s = seed;
  return () => {
    s = (s * 48271) % 2147483647;
    return s / 2147483647;
  };
}

/** Sparks where a piece lands. */
export function sparksAt(marks: readonly Mark[], each: number, air: IUniform<number>): Sprays {
  const random = dice(8161);
  const flecks: Fleck[] = [];
  for (const { t, p } of marks)
    for (let i = 0; i < each; i++) {
      const way = new Vector3(random() - 0.5, random() - 0.25, random() - 0.5).normalize();
      flecks.push({ from: p.clone(), speed: way.multiplyScalar(0.25 + 0.6 * random()), at: t + 0.01 * random(), life: 0.25 + 0.55 * random(), size: 0.0016 + 0.0014 * random(), colour: SPARK, weight: 0.7 });
    }
  return new Sprays(flecks, air, { lit: false, stretch: 5 });
}

/** The place being worked on at `t`: what happens near `t` counts most, so that the look never jumps. `rest` when nothing does. */
export function workAt(marks: readonly Mark[], t: number, into: Vector3, rest: Vector3): Vector3 {
  into.set(0, 0, 0);
  let sum = 0;
  for (const { t: when, p } of marks) {
    const gap = when - t;
    if (gap < -2.4) continue;
    if (gap > 2.4) break;
    const w = Math.exp(-gap * gap * 1.4);
    sum += w;
    into.addScaledVector(p, w);
  }
  const near = Math.min(1, sum);
  return into.multiplyScalar(near / Math.max(sum, 1e-6)).addScaledVector(rest, 1 - near);
}

interface Told {
  chapter: number;
  order: number;
  from: [number, number, number];
  axis: [number, number, number];
  spin: number;
  run?: Run;
}

interface Piece {
  node: Object3D;
  told: Told;
  home: Vector3;
  from: Vector3;
  axis: Vector3;
  middle: Vector3;
  /** Where it goes when the machine opens. */
  apart: Vector3;
  lands: number;
}

interface MachineTold {
  chapters: { id: string; weight: number }[];
  height: number;
  /** The machine runs from the end of this chapter. */
  runs: string;
  pace: 'tick' | 'flow';
}

export class MachineAssembly implements Assembly {
  readonly group = new Group();
  readonly size: Vector3;
  readonly chapters: readonly ForgeStageSpec[];
  readonly marks: Mark[] = [];
  whole = false;
  private readonly pieces: Piece[] = [];
  private readonly matters = new Map<string, Material>();
  private readonly told: MachineTold;
  private readonly unit: number;
  private readonly turn = new Quaternion();
  private plan: MakingPlan | null = null;
  private openings: readonly Opening[] = [];
  private runsFrom = 0;
  private sparks: Sprays | null = null;

  constructor(root: Object3D) {
    let top: Object3D | null = null;
    root.traverse((node) => {
      if (typeof node.userData.machine === 'string') top = node;
    });
    if (!top) throw new Error('not a machine');
    const machine = top as Object3D;
    this.told = JSON.parse(machine.userData.machine as string) as MachineTold;
    this.chapters = machineChapters(this.told.chapters);
    this.unit = 1 / this.told.height;
    this.group.scale.setScalar(this.unit);
    this.group.add(machine);
    this.group.updateMatrixWorld(true);
    const whole = new Box3().setFromObject(machine);
    this.size = whole.getSize(new Vector3());
    const centre = whole.getCenter(new Vector3());
    const pieces: Object3D[] = [];
    machine.traverse((node) => {
      if (typeof node.userData.piece === 'string') pieces.push(node);
    });
    for (const node of pieces) {
      const told = JSON.parse(node.userData.piece as string) as Told;
      const box = new Box3().setFromObject(node);
      // In heights of the machine; the pieces themselves are in the units of the file.
      const middle = box.getCenter(new Vector3());
      const wide = box.getSize(new Vector3());
      const from = new Vector3(...told.from);
      const c = middle.clone().sub(centre);
      const deep = Math.max(-0.75, Math.min(0.75, c.z * 5));
      const apart = wide.y > 0.7 * this.size.y ? from.clone().normalize().multiplyScalar(0.85) : new Vector3(c.x * 0.45, c.y * 0.3, deep);
      this.pieces.push({ node, told, home: node.position.clone(), from: from.divideScalar(this.unit), axis: new Vector3(...told.axis).normalize(), middle, apart: apart.divideScalar(this.unit), lands: 0 });
      node.traverse((one) => {
        const mesh = one as Mesh;
        if (!mesh.isMesh) return;
        const glass = (mesh.material as Material).name === 'glass';
        mesh.material = this.matter((mesh.material as Material).name);
        mesh.castShadow = mesh.receiveShadow = !glass;
        mesh.renderOrder = glass ? 2 : 0;
        mesh.frustumCulled = false;
      });
    }
    this.pieces.sort((a, b) => a.told.chapter - b.told.chapter || a.told.order - b.told.order);
  }

  private matter(name: string): Material {
    let made = this.matters.get(name);
    if (!made) {
      const known: MetalName = isMetal(name) ? name : 'steel';
      this.matters.set(name, (made = metal(known, { front: true, size: this.unit })));
    }
    return made;
  }

  learn(plan: MakingPlan, openings: readonly Opening[], air: IUniform<number>): void {
    this.plan = plan;
    this.openings = openings;
    this.marks.length = 0;
    plan.stages.forEach((stage, i) => {
      const mine = this.pieces.filter((p) => p.told.chapter === i);
      strokes(stage, mine.length, 0.7).forEach((t, k) => {
        // The first piece needs the time to come.
        mine[k]!.lands = Math.max(t, 0.9);
        this.marks.push({ t: mine[k]!.lands, p: mine[k]!.middle });
      });
      if (stage.id === this.told.runs) this.runsFrom = stage.end;
    });
    this.sparks?.dispose();
    this.sparks = sparksAt(this.marks, 16, air);
    this.sparks.mesh.scale.setScalar(1 / this.unit);
    this.group.add(this.sparks.mesh);
  }

  update(t: number): void {
    const { plan } = this;
    if (!plan) return;
    const drive = driveAt(plan, this.runsFrom, t, this.told.pace);
    const open = openAt(this.openings, t);
    this.whole = t > plan.madeAt && open === 0;
    for (const { node, told, home, from, axis, apart, lands } of this.pieces) {
      const { away, shown } = flightAt(t, lands);
      node.visible = shown > 0;
      if (!node.visible) continue;
      const { run } = told;
      const by = run ? runAt(run, drive, plan, this.runsFrom, t) : 0;
      node.position.copy(home).addScaledVector(from, away * 0.9).addScaledVector(apart, open);
      if (run?.how === 'slide' && run.along) node.position.addScaledVector(this.way.set(...run.along), by);
      const turns = away * told.spin + (run && run.how !== 'slide' ? by : 0);
      node.quaternion.copy(this.turn.setFromAxisAngle(axis, turns * TAU));
      node.scale.setScalar(0.35 + 0.65 * shown);
    }
  }
  private readonly way = new Vector3();

  dispose(): void {
    this.group.removeFromParent();
    this.sparks?.dispose();
    this.group.traverse((node) => (node as Mesh).geometry?.dispose());
    for (const material of this.matters.values()) material.dispose();
  }
}
