/**
 * What moves by itself round a town (`engine/fleet.ts`): taxis, buses and lorries of a modern city, boats and moorings on the river,
 * helicopter, light planes, balloons and airship above it. One `MatterSwarm` for each model, filled again at every picture from the pure
 * poses of the engine; nothing here keeps time.
 */
import { Color, Object3D } from 'three';
import { cityFront, type City } from '@/engine/city';
import { fleetOf, serviceAt, SERVICE_VEHICLES, type Craft } from '@/engine/fleet';
import type { Pose } from '@/engine/motion';
import type { SpawnPlan } from '@/engine/spawn-plan';
import { streetTrafficOf } from '@/engine/traffic';
import { PEOPLE_ABOARD } from '@/engine/cabin-life';
import { CrewSwarms } from './cabin-people';
import { MatterSwarm, TOWN_METRE } from './matter-swarm';
import { drivenPose, isRidden } from './ridden';

/** Paints of the vans, the cabs of the lorries and the motor boats: those of real firms, mostly white. */
const PAINTS = ['#f2f2ee', '#f2f2ee', '#1f4f8f', '#c8372d', '#e7b22c', '#2f7a57', '#33383d'].map((c) => new Color(c));
const PAINTED: ReadonlySet<string> = new Set(['van_delivery', 'lorry_box', 'boat_speed']);
/** The blades of the helicopter: where their lowest point stands from its middle and its skids (metres), and turns a second. */
const ROTOR = { forward: 2.05, up: 2.93, turns: 5.3 } as const;

export class FleetView {
  readonly object = new Object3D();
  private readonly swarms = new Map<string, MatterSwarm>();
  private readonly crafts: readonly Craft[];
  private readonly services: number;
  private readonly counts = new Map<string, number>();
  private readonly time = { value: 0 };
  /** Pilots and travellers of the craft in the air and of the motor boats. */
  private readonly crews: CrewSwarms | null;

  constructor(private readonly plan: SpawnPlan, private readonly city: City) {
    this.object.name = 'fleet';
    const fleet = fleetOf(city, plan.template, plan.seed);
    this.crafts = [...fleet.boats, ...fleet.moorings, ...fleet.aircraft];
    this.services = streetTrafficOf(plan).caps.service;
    const wanted = new Map<string, number>();
    const want = (file: string): void => void wanted.set(file, (wanted.get(file) ?? 0) + 1);
    for (const c of this.crafts) want(c.file);
    for (let i = 0; i < this.services; i += 1) want(serviceAt(i).file);
    if (wanted.has('heli_city')) want('heli_rotor');
    for (const [file, n] of wanted) this.swarms.set(file, new MatterSwarm(this.object, file, n, { time: this.time }));
    this.crews = PEOPLE_ABOARD ? new CrewSwarms(this.object, this.crafts.map((c) => c.file), this.time) : null;
  }

  drawCalls(): number {
    return [...this.swarms.values()].reduce((n, s) => n + s.drawCalls(), 0) + (this.crews?.drawCalls() ?? 0);
  }

  update(t: number): void {
    this.time.value = t; // the propellers turn in the drawing of their plane (`shapes/spin.ts`)
    this.counts.clear();
    this.crews?.begin();
    const front = cityFront(this.city, t, this.plan.durationSec);
    const traffic = streetTrafficOf(this.plan);
    for (let slot = 0; slot < this.services; slot += 1) {
      const pose = traffic.poseAt('service', slot, t);
      if (pose) this.draw(serviceAt(slot).file, pose, Math.floor(slot / SERVICE_VEHICLES.length) + slot);
    }
    for (const craft of this.crafts) {
      if (craft.reach > front + 0.5) continue;
      const own = craft.at(t);
      if (isRidden(own.x, own.z, t)) continue; // the ride view sits in this one
      const pose = drivenPose(own.x, own.z, t) ?? own;
      this.draw(craft.file, pose, craft.id);
      this.crews?.board(craft.file, pose, this.city.propScale);
      if (craft.file === 'heli_city') this.drawRotor(pose, t);
    }
    for (const [file, swarm] of this.swarms) {
      swarm.count = this.counts.get(file) ?? 0;
      swarm.sync();
    }
    this.crews?.end();
  }

  private draw(file: string, pose: Pose, id: number): void {
    const swarm = this.swarms.get(file);
    if (!swarm) return;
    const i = this.counts.get(file) ?? 0;
    this.counts.set(file, i + 1);
    swarm.place(i, pose.x, pose.y, pose.z, -pose.yaw, { size: this.city.propScale, pitch: pose.pitch ?? 0, roll: pose.roll ?? 0 });
    if (PAINTED.has(file)) swarm.tint(i, PAINTS[(id * 3 + 1) % PAINTS.length]!);
  }

  private drawRotor(pose: Pose, t: number): void {
    const metre = TOWN_METRE * this.city.propScale;
    const lean = Math.sin(pose.roll ?? 0) * ROTOR.up;
    const pitch = pose.pitch ?? 0;
    const ahead = Math.cos(pitch) * ROTOR.forward - Math.sin(pitch) * ROTOR.up;
    const c = Math.cos(pose.yaw);
    const s = Math.sin(pose.yaw);
    this.draw('heli_rotor', {
      x: pose.x + (c * ahead - s * lean) * metre,
      y: pose.y + (Math.cos(pose.roll ?? 0) * Math.cos(pitch) * ROTOR.up + Math.sin(pitch) * ROTOR.forward) * metre,
      z: pose.z + (s * ahead + c * lean) * metre,
      yaw: t * ROTOR.turns * Math.PI * 2,
    }, 0);
  }

  dispose(): void {
    for (const swarm of this.swarms.values()) swarm.dispose();
    this.crews?.dispose();
    this.object.removeFromParent();
  }
}
