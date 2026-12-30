/**
 * The plinth belongs to the making of a figurine: a figure that moves stands on the floor (owner's rule).
 * The moves were written on top of the plinth, with steps that go down to the floor beside it: the figure is let down by what is left under its lowest foot.
 */
import { Matrix4, Vector3, type Bone, type Mesh, type Object3D, type SkinnedMesh } from 'three';

/** `skin_plinth` of the figures, `plinth` of the older files. */
export const PLINTH = /(^|_)plinth/;
const FOOT = /^foot_[lr]$/;
/** A plinth that has left its place by this share of the figure's height is a thing of the move (a record that is thrown). */
const GONE = 0.02;

/** How far a figure is let down: `feet` are the heights of its feet above where they rest, `top` the height of the plinth. */
export function letDown(feet: readonly number[], top: number): number {
  if (feet.length === 0) return top;
  return Math.min(top, Math.max(0, Math.min(...feet) + top));
}

/** The points a mesh draws: a fight version keeps its plinth in the table of the body. */
function drawnPoints(mesh: Mesh): number[] {
  const { index, attributes } = mesh.geometry;
  return index ? [...new Set(index.array)] : [...Array(attributes.position!.count).keys()];
}

interface Foot {
  joint: Object3D;
  rest: number;
}

export class ChibiGround {
  /** The plinth is shown and the figure stands on it: while it is being made. */
  standing = false;
  /** How far the figure is let down now. */
  drop = 0;
  private readonly plinths: Mesh[] = [];
  private readonly feet: Foot[] = [];
  private readonly top: number;
  private readonly carrier: Object3D | null = null;
  private readonly carrierRest = new Vector3();
  private readonly at = new Vector3();
  private readonly home = new Matrix4();

  /** `root` in the pose it was modelled in, its matrices up to date; `height` of the figure. */
  constructor(
    private readonly root: Object3D,
    private readonly height: number,
  ) {
    let top = 0;
    let floor = Infinity;
    root.traverse((node) => {
      const mesh = node as Mesh;
      if (mesh.isMesh && PLINTH.test(mesh.name)) this.plinths.push(mesh);
      if ((node as Bone).isBone && FOOT.test(node.name)) this.feet.push({ joint: node, rest: this.heightOf(node) });
    });
    for (const mesh of this.plinths) {
      for (const i of drawnPoints(mesh)) {
        const y = this.vertex(mesh, i).y;
        top = Math.max(top, y);
        floor = Math.min(floor, y);
      }
    }
    this.top = this.plinths.length > 0 ? top - floor : 0;
    const joint = this.jointOf(this.plinths[0]);
    if (joint && joint.name !== 'root') {
      this.carrier = joint;
      this.placeOf(joint, this.carrierRest);
    }
  }

  /** The height of the plinth. */
  get step(): number {
    return this.top;
  }

  /** After the figure has moved; answers how far it is let down. */
  update(): number {
    const thrown = this.carrier !== null && this.placeOf(this.carrier, this.at).distanceTo(this.carrierRest) > GONE * this.height;
    for (const mesh of this.plinths) mesh.visible = this.standing || thrown;
    this.drop = this.standing ? 0 : letDown(this.feet.map((f) => this.heightOf(f.joint) - f.rest), this.top);
    return this.drop;
  }

  private vertex(mesh: Mesh, i: number): Vector3 {
    this.at.fromBufferAttribute(mesh.geometry.attributes.position!, i);
    if ((mesh as SkinnedMesh).isSkinnedMesh) (mesh as SkinnedMesh).applyBoneTransform(i, this.at);
    return this.inRoot(this.at.applyMatrix4(mesh.matrixWorld));
  }

  private jointOf(mesh: Mesh | undefined): Object3D | null {
    const skin = mesh as SkinnedMesh | undefined;
    if (!skin?.isSkinnedMesh) return null;
    return skin.skeleton.bones[skin.geometry.attributes.skinIndex!.getX(drawnPoints(skin)[0] ?? 0)] ?? null;
  }

  private placeOf(node: Object3D, into: Vector3): Vector3 {
    return this.inRoot(node.getWorldPosition(into));
  }

  private heightOf(node: Object3D): number {
    return this.placeOf(node, this.at).y;
  }

  /** Free of where the figure stands on the stage. */
  private inRoot(p: Vector3): Vector3 {
    return p.applyMatrix4(this.home.copy(this.root.matrixWorld).invert());
  }
}
