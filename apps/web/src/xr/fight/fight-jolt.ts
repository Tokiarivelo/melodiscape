/**
 * What the clips cannot say: a body is loose. Struck, each part goes on by itself for a moment, the head after the chest, the forearm after the arm, and dies down; in the air the limbs beat it. Turned in the
 * frame of its parent over whatever clip is shown, from the state and nothing else: the same moment gives the same picture.
 */
import { Euler, Quaternion, type Object3D } from 'three';
import type { Jolt } from '../../engine/duel/types';

interface Loose {
  readonly bone: string;
  /** Degrees, forward and to the side, for the strongest blow. */
  readonly pitch: number;
  readonly roll: number;
  /** Seconds it is late on the blow; turns a second. */
  readonly late: number;
  readonly pace: number;
}
const STRUCK: readonly Loose[] = [
  { bone: 'spine', pitch: -5, roll: 5, late: 0, pace: 2.6 },
  { bone: 'chest', pitch: -9, roll: 8, late: 0.02, pace: 2.6 },
  { bone: 'head', pitch: -17, roll: 14, late: 0.06, pace: 2.9 },
  { bone: 'arm_l', pitch: -26, roll: 16, late: 0.05, pace: 2.4 },
  { bone: 'arm_r', pitch: -20, roll: -14, late: 0.07, pace: 2.2 },
  { bone: 'fore_l', pitch: -34, roll: 10, late: 0.1, pace: 2.6 },
  { bone: 'fore_r', pitch: -18, roll: -8, late: 0.12, pace: 2.4 },
];
const FLYING: readonly Loose[] = [
  { bone: 'head', pitch: 9, roll: 7, late: 0.05, pace: 1.7 },
  { bone: 'arm_l', pitch: 24, roll: 18, late: 0, pace: 2.1 },
  { bone: 'arm_r', pitch: 20, roll: -16, late: 0.13, pace: 1.9 },
  { bone: 'fore_l', pitch: 22, roll: 0, late: 0.1, pace: 2.1 },
  { bone: 'thigh_l', pitch: 20, roll: 4, late: 0, pace: 2 },
  { bone: 'thigh_r', pitch: -20, roll: -4, late: 0.04, pace: 2 },
  { bone: 'shin_l', pitch: 18, roll: 0, late: 0.09, pace: 2 },
  { bone: 'shin_r', pitch: -18, roll: 0, late: 0.12, pace: 2 },
];
const DIES = 5.5;
const DEG = Math.PI / 180;

/** Share of its swing at this moment, -1 to 1. */
export function swingOf({ late, pace }: Pick<Loose, 'late' | 'pace'>, t: number, dies: number): number {
  const since = t - late;
  return since <= 0 ? 0 : Math.exp(-dies * since) * Math.sin(2 * Math.PI * pace * since);
}

export class FightJolt {
  private readonly bones = new Map<string, Object3D>();
  private readonly kept: [Object3D, Quaternion][] = [];
  private readonly turn = new Quaternion();
  private readonly angles = new Euler();

  constructor(root: Object3D) {
    for (const { bone } of [...STRUCK, ...FLYING]) {
      const found = root.getObjectByName(bone);
      if (found) this.bones.set(bone, found);
    }
  }
  /** Before the clips are read: a bone they leave alone must not keep our turn. */
  undo(): void {
    for (const [bone, was] of this.kept) bone.quaternion.copy(was);
    this.kept.length = 0;
  }
  show(jolt: Jolt | null | undefined): void {
    if (!jolt || jolt.size <= 0) return;
    for (const loose of jolt.flies ? FLYING : STRUCK) {
      const bone = this.bones.get(loose.bone);
      if (!bone) continue;
      const share = jolt.size * swingOf(loose, jolt.t, jolt.flies ? 0.9 : DIES);
      this.kept.push([bone, bone.quaternion.clone()]);
      this.turn.setFromEuler(this.angles.set(loose.pitch * share * DEG, 0, loose.roll * share * jolt.side * DEG));
      bone.quaternion.premultiply(this.turn);
    }
  }
}
