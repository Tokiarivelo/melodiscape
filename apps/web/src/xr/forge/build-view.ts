/**
 * Build and assemble view of the forge stage (spec 18 tasks 3.3, 4.2): every part of a `music-world.build.v1` object
 * drawn with one InstancedMesh per primitive (plus one unlit mesh for lamps), posed from the pure arrival of `t`.
 * The front walls are cut away while the rooms are furnished; machine parts run on the beat grid once assembled.
 * Machine mechanics (phase 8): dotted guide lines of the exploded view, drum pins that pluck the comb on the melody
 * notes, cables that grow along their path on sustained notes.
 */
import {
  BoxGeometry,
  BufferAttribute,
  BufferGeometry,
  CatmullRomCurve3,
  Color,
  CylinderGeometry,
  Euler,
  Group,
  InstancedMesh,
  LineDashedMaterial,
  LineSegments,
  Matrix4,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  Quaternion,
  TubeGeometry,
  Vector3,
  type Material,
} from 'three';
import type { Build } from '@/templates/generated';
import { APPEAR_SEC, cutawayOpen, explodedPose, partPose, partProgressAt, type BuildTimeline } from '../../engine/forge/build';
import { compileDrumMelody, drumAngle, toothLift } from '../../engine/forge/drum-pins';
import { compileGrowth, growthAt, guideLine, type MachineMechanics } from '../../engine/forge/mechanics';
import { motionAt } from '../../engine/forge/motion';
import type { ForgeAnalysis } from '../../engine/forge/types';

/** Segments along a cable; growth shows whole segments. */
const CABLE_SEGMENTS = 48;
const CABLE_SIDES = 6;
const PIN_SIZE = { x: 0.03, y: 0.018, z: 0.018 };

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

export function createBuildView(
  object: Build,
  timeline: BuildTimeline,
  analysis: ForgeAnalysis,
  mechanics: MachineMechanics = {},
): BuildView {
  const beats = [...analysis.beats].sort((a, b) => a - b);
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

  const indexOf = new Map(object.parts.map((p, i) => [p.id, i]));

  // Guide lines of the exploded view (assemble family only).
  const guides =
    object.family === 'assemble'
      ? new LineSegments(
          new BufferGeometry().setAttribute('position', new BufferAttribute(new Float32Array(object.parts.length * 6), 3)),
          new LineDashedMaterial({ color: '#cfd8e3', dashSize: 0.04, gapSize: 0.035, transparent: true, opacity: 0.7 }),
        )
      : null;
  if (guides) {
    guides.frustumCulled = false;
    root.add(guides);
    materials.push(guides.material as Material);
  }

  // Drum pins and plucked teeth.
  const drum = mechanics.drum;
  const drumIndex = drum ? indexOf.get(drum.partId) : undefined;
  const melody = drum && drumIndex !== undefined ? compileDrumMelody(analysis, timeline.runStart, drum.toothIds.length, drum.spin) : null;
  const toothOfPart = new Map<number, number>();
  drum?.toothIds.forEach((id, k) => {
    const pi = indexOf.get(id);
    if (pi !== undefined) toothOfPart.set(pi, k);
  });
  const drumFrame = new Group();
  const extraGeometries: BufferGeometry[] = [];
  if (drum && melody && drumIndex !== undefined && melody.pins.length > 0) {
    const pinGeometry = new BoxGeometry(1, 1, 1);
    extraGeometries.push(pinGeometry);
    const pinMaterial = new MeshStandardMaterial({ color: '#e9eef2', roughness: 0.35, metalness: 0.6 });
    materials.push(pinMaterial);
    const pins = new InstancedMesh(pinGeometry, pinMaterial, melody.pins.length);
    const pm = new Matrix4();
    const pq = new Quaternion();
    const pe = new Euler();
    const pp = new Vector3();
    const ps = new Vector3(PIN_SIZE.x, PIN_SIZE.y, PIN_SIZE.z);
    melody.pins.forEach((pin, k) => {
      const tooth = object.parts[indexOf.get(drum.toothIds[pin.tooth]!) ?? drumIndex]!;
      // Drum frame: y is the drum axis (world z), the pin faces the comb (+x) once the drum has turned by its angle.
      const r = drum.radius + PIN_SIZE.x / 2 - 0.004;
      pp.set(r * Math.cos(pin.angle), tooth.position.z - object.parts[drumIndex]!.position.z, r * Math.sin(pin.angle));
      pq.setFromEuler(pe.set(0, -pin.angle, 0));
      pins.setMatrixAt(k, pm.compose(pp, pq, ps));
    });
    pins.frustumCulled = false;
    drumFrame.add(pins);
    root.add(drumFrame);
  }

  // Cables grow along their path during their stage.
  const cables = (mechanics.cables ?? []).flatMap((spec) => {
    const stage = timeline.stages.find((st) => st.id === spec.stage);
    if (!stage) return [];
    const curve = new CatmullRomCurve3(spec.points.map((p) => new Vector3(p.x, p.y, p.z)));
    const geometry = new TubeGeometry(curve, CABLE_SEGMENTS, spec.radius, CABLE_SIDES, false);
    const material = new MeshStandardMaterial({ color: spec.color, roughness: 0.4, metalness: 0.7 });
    extraGeometries.push(geometry);
    materials.push(material);
    const mesh = new Mesh(geometry, material);
    mesh.frustumCulled = false;
    root.add(mesh);
    return [{ mesh, growth: compileGrowth(analysis, stage.start, stage.end) }];
  });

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
      const guideAt = guides?.geometry.getAttribute('position') as BufferAttribute | undefined;
      guideAt?.array.fill(0);
      for (const { mesh, parts } of batches) {
        parts.forEach((pi, k) => {
          const part = object.parts[pi]!;
          const appear = timeline.partAppear[pi]!;
          const pose =
            progress[pi]! <= 0 && t >= appear ? explodedPose(part, (t - appear) / APPEAR_SEC) : partPose(part, progress[pi]!);
          if (!pose.visible || (open && part.cutaway)) {
            mesh.setMatrixAt(k, hidden);
            if (pi === drumIndex) drumFrame.visible = false;
            return;
          }
          const line = guideAt ? guideLine(part, pose, progress[pi]!) : null;
          if (line && guideAt) {
            guideAt.setXYZ(pi * 2, line.from.x, line.from.y, line.from.z);
            guideAt.setXYZ(pi * 2 + 1, line.to.x, line.to.y, line.to.z);
          }
          const tooth = toothOfPart.get(pi);
          const plucked = melody && drum && tooth !== undefined && t >= timeline.runStart && progress[pi]! >= 1;
          const run = plucked
            ? { dx: 0, dy: toothLift(melody, tooth, t) * drum.lift, dz: 0, rx: 0, ry: 0, rz: 0, visible: true }
            : part.motion && t >= timeline.runStart
              ? motionAt(part.motion, beats, t, progress[pi]!)
              : null;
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
          if (pi === drumIndex && drum) {
            // The pins ride on the drum: same place and turn, without its size.
            drumFrame.visible = true;
            drumFrame.position.copy(pos);
            const spin = run ? drumAngle(beats, t, drum.spin) : 0;
            drumFrame.quaternion.setFromEuler(e.set(part.rotationX, part.rotationY + pose.ry + spin, 0));
          }
        });
        mesh.instanceMatrix.needsUpdate = true;
      }
      if (guides && guideAt) {
        guideAt.needsUpdate = true;
        guides.computeLineDistances();
      }
      for (const { mesh, growth } of cables) {
        const g = growthAt(growth, t);
        mesh.visible = g > 0;
        mesh.geometry.setDrawRange(0, Math.round(g * CABLE_SEGMENTS) * CABLE_SIDES * 6);
      }
    },
    dispose() {
      for (const g of [...Object.values(geometries), ...extraGeometries]) g.dispose();
      guides?.geometry.dispose();
      for (const mat of materials) mat.dispose();
    },
  };
}
