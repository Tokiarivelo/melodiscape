/**
 * Build and assemble view of the forge stage (spec 18 tasks 3.3, 4.2): every part of a `music-world.build.v1` object
 * drawn with one InstancedMesh per primitive (plus one unlit mesh for lamps), posed from the pure arrival of `t`.
 * The front walls are cut away while the rooms are furnished; machine parts run on the beat grid once assembled.
 */
import {
  BoxGeometry,
  Color,
  CylinderGeometry,
  Euler,
  Group,
  InstancedMesh,
  Matrix4,
  MeshBasicMaterial,
  MeshStandardMaterial,
  Quaternion,
  Vector3,
  type BufferGeometry,
  type Material,
} from 'three';
import type { Build } from '@/templates/generated';
import { APPEAR_SEC, cutawayOpen, explodedPose, partPose, partProgressAt, type BuildTimeline } from '../../engine/forge/build';
import { motionAt } from '../../engine/forge/motion';

/** Largest side of the object on the pedestal, scene units. */
export const BUILD_FOOTPRINT = 1.7;

export interface BuildView {
  readonly root: Group;
  update(t: number): void;
  dispose(): void;
}

interface Batch {
  mesh: InstancedMesh;
  parts: number[];
}

export function createBuildView(object: Build, timeline: BuildTimeline, beats: readonly number[]): BuildView {
  const root = new Group();
  let minX = Infinity;
  let maxX = -Infinity;
  let minZ = Infinity;
  let maxZ = -Infinity;
  let minY = Infinity;
  for (const p of object.parts) {
    minX = Math.min(minX, p.position.x - p.size.x / 2);
    maxX = Math.max(maxX, p.position.x + p.size.x / 2);
    minZ = Math.min(minZ, p.position.z - p.size.z / 2);
    maxZ = Math.max(maxZ, p.position.z + p.size.z / 2);
    minY = Math.min(minY, p.position.y - p.size.y / 2);
  }
  const scale = BUILD_FOOTPRINT / Math.max(maxX - minX, maxZ - minZ, 1e-3);
  root.scale.setScalar(scale);
  root.position.set(-((minX + maxX) / 2) * scale, -minY * scale, -((minZ + maxZ) / 2) * scale);

  const geometries: Record<string, BufferGeometry> = {
    box: new BoxGeometry(1, 1, 1),
    cylinder: new CylinderGeometry(0.5, 0.5, 1, 16),
  };
  const lit = new MeshStandardMaterial({ roughness: 0.75, metalness: 0.05 });
  const glow = new MeshBasicMaterial({ toneMapped: false });
  const materials: Material[] = [lit, glow];
  const batches: Batch[] = [];
  for (const prim of ['box', 'cylinder'] as const) {
    for (const glowing of [false, true]) {
      const parts = object.parts.flatMap((p, i) => (p.primitive === prim && p.glow === glowing ? [i] : []));
      if (parts.length === 0) continue;
      const mesh = new InstancedMesh(geometries[prim]!, glowing ? glow : lit, parts.length);
      mesh.frustumCulled = false;
      const c = new Color();
      parts.forEach((pi, k) => mesh.setColorAt(k, c.set(object.parts[pi]!.color)));
      root.add(mesh);
      batches.push({ mesh, parts });
    }
  }

  const progress = new Float32Array(object.parts.length);
  const m = new Matrix4();
  const q = new Quaternion();
  const e = new Euler();
  const pos = new Vector3();
  const scl = new Vector3();
  const hidden = new Matrix4().makeScale(0, 0, 0);

  return {
    root,
    update(t) {
      partProgressAt(timeline, t, progress);
      const open = cutawayOpen(timeline, t);
      for (const { mesh, parts } of batches) {
        parts.forEach((pi, k) => {
          const part = object.parts[pi]!;
          const appear = timeline.partAppear[pi]!;
          const pose =
            progress[pi]! <= 0 && t >= appear ? explodedPose(part, (t - appear) / APPEAR_SEC) : partPose(part, progress[pi]!);
          if (!pose.visible || (open && part.cutaway)) {
            mesh.setMatrixAt(k, hidden);
            return;
          }
          const run = part.motion && t >= timeline.runStart ? motionAt(part.motion, beats, t, progress[pi]!) : null;
          const sy = part.size.y * pose.sy;
          pos.set(
            part.position.x + pose.dx + (run?.dx ?? 0),
            part.position.y + pose.dy + (pose.fromBase ? -(part.size.y - sy) / 2 : 0) + (run?.dy ?? 0),
            part.position.z + pose.dz + (run?.dz ?? 0),
          );
          e.set(part.rotationX + (run?.rx ?? 0), part.rotationY + pose.ry + (run?.ry ?? 0), run?.rz ?? 0);
          q.setFromEuler(e);
          const blink = run?.visible === false ? 0 : 1;
          scl.set(part.size.x * pose.sx * blink, sy * blink, part.size.z * pose.sz * blink);
          mesh.setMatrixAt(k, m.compose(pos, q, scl));
        });
        mesh.instanceMatrix.needsUpdate = true;
      }
    },
    dispose() {
      for (const g of Object.values(geometries)) g.dispose();
      for (const mat of materials) mat.dispose();
    },
  };
}
