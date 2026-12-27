/**
 * The tour line of a world without a town (V01, `engine/tour.ts`): a glowing rail round the world and a short line of real craft
 * (`scripts/blender/build_tour.py`: submarine, bathysphere, diver, airship, flying saucer, flying ship) that run just above it, with their screws and propellers
 * turning. The rail is a round tube, a flat light band or a string of beads, tinted by the template palette. Until a model has loaded (or when
 * it cannot) a simple capsule stands in. Everything moves from the pure `podBody`, so a seek shows the same picture; the pod the ride view sits
 * in is not drawn, its cabin (`ride-cockpit.ts`, the same file) is.
 */
import { AdditiveBlending, CapsuleGeometry, Color, DoubleSide, InstancedMesh, Matrix4, Mesh, MeshBasicMaterial, MeshStandardMaterial, Object3D, Quaternion, RingGeometry, SphereGeometry, TorusGeometry, Vector3 } from 'three';
import { cabinPoint } from '@/engine/ride-seats';
import { podBody, podCraft, podPlace, tourFrame, TOUR_SPINNERS, type Tour } from '@/engine/tour';
import { MatterSwarm } from './matter-swarm';
import { drivenPose, isRidden } from './ridden';

const BASE_RAIL: Readonly<Record<Tour['domain'], string>> = { sea: '#35e0c8', sky: '#b88cff' };
const TURN = Math.PI * 2;

export class TourView {
  readonly object = new Object3D();
  /** One for each model of the line: its craft and what turns on them. */
  private readonly swarms = new Map<string, MatterSwarm>();
  private readonly counts = new Map<string, number>();
  private readonly time = { value: 0 };
  private readonly railMaterials: Array<MeshStandardMaterial | MeshBasicMaterial> = [];
  private readonly parts: Array<Mesh | InstancedMesh> = [];
  private readonly m = new Matrix4();
  private readonly q = new Quaternion();
  private readonly pos = new Vector3();
  private readonly one = new Vector3(1, 1, 1);

  constructor(private readonly tour: Tour) {
    this.object.name = 'tour';
    const colour = new Color(BASE_RAIL[tour.domain]).lerp(new Color(tour.tint), 0.4);
    this.addRail(colour);
    const capsule = new CapsuleGeometry(0.2, 0.6, 4, 12).rotateZ(Math.PI / 2).translate(0, 0.2, 0);
    const standIn = { geometry: capsule, material: new MeshStandardMaterial({ color: new Color('#e8eefc'), roughness: 0.4, metalness: 0.2 }) };
    const wanted = new Map<string, number>();
    const turning = new Map<string, number>();
    for (let pod = 0; pod < tour.pods; pod += 1) {
      const { file } = podCraft(tour, pod);
      wanted.set(file, (wanted.get(file) ?? 0) + 1);
      for (const s of TOUR_SPINNERS[file]) turning.set(s.file, (turning.get(s.file) ?? 0) + 1);
    }
    for (const [file, n] of wanted) this.swarms.set(file, new MatterSwarm(this.object, file, n, { standIn, time: this.time }));
    for (const [file, n] of turning) this.swarms.set(file, new MatterSwarm(this.object, file, n));
  }

  private addRail(colour: Color): void {
    const { radius, height, girth, rail, length } = this.tour;
    const glow = (c: Color, k: number): MeshStandardMaterial => {
      const material = new MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: k, roughness: 0.4 });
      this.railMaterials.push(material);
      return material;
    };
    const add = (mesh: Mesh | InstancedMesh): void => {
      mesh.frustumCulled = false;
      this.parts.push(mesh);
      this.object.add(mesh);
    };
    if (rail === 'band') {
      // a flat road of light under the pods
      const g = new RingGeometry(radius - girth * 0.16, radius + girth * 0.16, 192, 1);
      g.rotateX(-Math.PI / 2);
      g.translate(0, height - girth * 0.12, 0);
      const material = new MeshBasicMaterial({ color: colour, transparent: true, opacity: 0.55, side: DoubleSide, blending: AdditiveBlending, depthWrite: false });
      this.railMaterials.push(material);
      const mesh = new Mesh(g, material);
      mesh.name = 'tour:band';
      add(mesh);
      return;
    }
    const tube = new TorusGeometry(radius, girth * (rail === 'beads' ? 0.015 : 0.06), 6, 192);
    tube.rotateX(Math.PI / 2);
    tube.translate(0, height - girth * 0.12, 0);
    const ring = new Mesh(tube, glow(colour, rail === 'beads' ? 0.5 : 0.9));
    ring.name = 'tour:ring';
    add(ring);
    if (rail === 'beads') {
      const count = Math.round(length / (girth * 0.9));
      const beads = new InstancedMesh(new SphereGeometry(girth * 0.07, 8, 6), glow(colour, 1.4), count);
      beads.name = 'tour:beads';
      for (let i = 0; i < count; i += 1) {
        const f = tourFrame(this.tour, (i / count) * length);
        beads.setMatrixAt(i, this.m.compose(this.pos.set(f.x, height - girth * 0.12, f.z), this.q.identity(), this.one));
      }
      beads.instanceMatrix.needsUpdate = true;
      add(beads);
    }
  }

  drawCalls(): number {
    return [...this.swarms.values()].reduce((n, s) => n + s.drawCalls(), this.parts.length);
  }

  /** Every picture, also in a pause: the level of detail follows the eye, and one may board or leave a pod while the song waits. */
  update(t: number): void {
    const { tour } = this;
    this.time.value = t;
    this.counts.clear();
    const next = (file: string): number => {
      const i = this.counts.get(file) ?? 0;
      this.counts.set(file, i + 1);
      return i;
    };
    for (let pod = 0; pod < tour.pods; pod += 1) {
      const own = podBody(tour, pod, t);
      if (isRidden(own.x, own.z, t)) continue; // the ride view sits in this one
      const { file, span, metre, cx } = podCraft(tour, pod);
      const away = drivenPose(own.x, own.z, t); // somebody drives it: its cabin is there
      const place = away ? { ...away, hx: Math.cos(away.yaw), hz: Math.sin(away.yaw) } : podPlace(tour, pod, t);
      const body = away ? { ...place, ...cabinPoint(place, [cx, 0, 0], metre) } : own;
      const yaw = Math.atan2(-body.hz, body.hx);
      this.swarms.get(file)!.place(next(file), body.x, body.y, body.z, yaw, { span, pitch: away?.pitch ?? 0, roll: away?.roll ?? 0 });
      for (const s of TOUR_SPINNERS[file]) {
        // a copy stands on its lowest point, and turns about it: put that point where the hub leaves it
        const roll = (t * s.turns * TURN) % TURN;
        const foot = cabinPoint(place, [s.at[0] + s.mid, s.at[1] - s.r * Math.cos(roll), s.at[2] - s.r * Math.sin(roll)], metre);
        this.swarms.get(s.file)!.place(next(s.file), foot.x, foot.y, foot.z, yaw, { span: 2 * s.r * metre, roll });
      }
    }
    for (const [file, swarm] of this.swarms) {
      swarm.count = this.counts.get(file) ?? 0;
      swarm.sync();
    }
  }

  dispose(): void {
    for (const part of this.parts) {
      part.geometry.dispose();
      if ((part as InstancedMesh).isInstancedMesh) (part as InstancedMesh).dispose();
    }
    for (const swarm of this.swarms.values()) swarm.dispose();
    for (const m of this.railMaterials) m.dispose();
  }
}
