/**
 * Chips and chisel of the forge stage (spec 18 task 1.6): one InstancedMesh of chips and a small procedural chisel and
 * mallet, placed from the pure `chipsAt` / `toolAt` in the carve space (model units of the baked field).
 */
import {
  Color,
  ConeGeometry,
  CylinderGeometry,
  Group,
  IcosahedronGeometry,
  InstancedMesh,
  Matrix4,
  Mesh,
  MeshStandardMaterial,
  Quaternion,
  Vector3,
  type Object3D,
} from 'three';
import { chipsAt, toolAt } from '../../engine/forge/chips';
import { surfaceAlong, type ForgeField } from '../../engine/forge/field';
import type { ForgeState, ForgeTimeline } from '../../engine/forge/types';
import type { RenderQuality } from '../quality-tier';

export const CHIP_CAPACITY: Readonly<Record<RenderQuality, number>> = { high: 1500, low: 400 };
const STEEL = new Color('#b9c0c8');
const WOOD = new Color('#8a5a34');
const UP = new Vector3(0, 1, 0);

export interface ChipsView {
  readonly root: Object3D;
  update(t: number, state: ForgeState): void;
  dispose(): void;
}

export function createChipsView(
  field: ForgeField,
  timeline: ForgeTimeline,
  stone: Color,
  quality: RenderQuality,
): ChipsView {
  const meta = field.meta;
  const height = meta.block.max[1] - meta.block.min[1];
  const root = new Group();
  const capacity = CHIP_CAPACITY[quality];
  const chipGeometry = new IcosahedronGeometry(1, 0);
  const chipMaterial = new MeshStandardMaterial({ color: stone, roughness: 0.95, flatShading: true });
  const chips = new InstancedMesh(chipGeometry, chipMaterial, capacity);
  chips.frustumCulled = false;
  chips.count = 0;
  root.add(chips);

  // Chisel: a steel bar with a bevelled tip along -y (tip at the origin), a mallet that swings onto its head.
  const steel = new MeshStandardMaterial({ color: STEEL, metalness: 0.8, roughness: 0.35 });
  const wood = new MeshStandardMaterial({ color: WOOD, roughness: 0.7 });
  const len = height * 0.32;
  const bar = new CylinderGeometry(height * 0.012, height * 0.014, len, 10);
  bar.translate(0, len / 2 + height * 0.03, 0);
  const tipGeometry = new ConeGeometry(height * 0.014, height * 0.03, 10);
  tipGeometry.rotateX(Math.PI);
  tipGeometry.translate(0, height * 0.015, 0);
  const headGeometry = new CylinderGeometry(height * 0.04, height * 0.04, height * 0.1, 14);
  headGeometry.rotateZ(Math.PI / 2);
  const handleGeometry = new CylinderGeometry(height * 0.01, height * 0.01, height * 0.25, 8);
  handleGeometry.translate(0, -height * 0.125, 0);
  const chisel = new Group();
  chisel.add(new Mesh(bar, steel), new Mesh(tipGeometry, steel));
  const mallet = new Group();
  mallet.add(new Mesh(headGeometry, wood), new Mesh(handleGeometry, wood));
  const malletPivot = new Group();
  malletPivot.position.set(0, len + height * 0.07, 0);
  malletPivot.add(mallet);
  chisel.add(malletPivot);
  root.add(chisel);

  const m = new Matrix4();
  const q = new Quaternion();
  const pos = new Vector3();
  const scale = new Vector3();
  const axis = new Vector3();
  const dir = new Vector3();

  return {
    root,
    update(t, state) {
      const list = chipsAt(timeline, meta, t, capacity);
      for (let i = 0; i < list.length; i++) {
        const c = list[i]!;
        axis.set(0.3, 1, 0.5).normalize();
        q.setFromAxisAngle(axis, c.spin);
        pos.set(c.x, c.y, c.z);
        scale.setScalar(c.size * height * c.alpha);
        chips.setMatrixAt(i, m.compose(pos, q, scale));
      }
      chips.count = list.length;
      chips.instanceMatrix.needsUpdate = true;

      const tool = toolAt(timeline, meta, t);
      chisel.visible = tool.visible;
      if (tool.visible) {
        const at = surfaceAlong(field, tool.tip, tool.normal, state.rough, state.fine);
        dir.set(...tool.normal).normalize();
        chisel.position.set(...at);
        chisel.quaternion.setFromUnitVectors(UP, dir);
        // The mallet lies on the chisel head on the hit and rises 70° between hits.
        malletPivot.rotation.z = tool.raise * 1.2;
        mallet.position.set(height * 0.05 * (1 - tool.raise), height * 0.12, 0);
      }
    },
    dispose() {
      chipGeometry.dispose();
      chipMaterial.dispose();
      for (const g of [bar, tipGeometry, headGeometry, handleGeometry]) g.dispose();
      steel.dispose();
      wood.dispose();
    },
  };
}
