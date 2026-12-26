/**
 * The zoo and the funfair of a town (`engine/zoo.ts`, `engine/funfair.ts`): the models of the layout, one swarm a kind (`matter-swarm.ts`:
 * each surface its matter, each copy the detail its distance deserves). The layout is a pure function of the estate.
 */
import { Color, Object3D } from 'three';
import type { ZooEstate } from '@/engine/city';
import { coasterCar } from '@/engine/coaster-track';
import { rideFraction, zooLayout, zooPose, zooSchedule, type ZooItem, type ZooNote, type ZooTiming } from '@/engine/zoo';
import { specOf } from '../shapes/model-catalog';
import { MatterSwarm } from './matter-swarm';

const hash = (n: number): number => {
  const v = Math.sin(n * 12.9898 + 78.233) * 43758.5453;
  return v - Math.floor(v);
};

/** The car of the coaster as it is drawn: its length, and how far its lowest wheel is under the rails (metres). */
const CAR_SPAN = 2.56;
const CAR_UNDER = 0.165;

interface Drawn {
  readonly swarm: MatterSwarm;
  readonly items: readonly { readonly item: ZooItem; readonly timing: ZooTiming }[];
}

export class ZooView {
  readonly object = new Object3D();
  private readonly drawn: Drawn[] = [];
  private readonly time = { value: 0 };
  private lastT = Number.NaN;

  /** The zoo is built by the notes: `notes` are the notes of the song (landing time and instrument). */
  constructor(zoo: ZooEstate | readonly ZooItem[], notes: readonly ZooNote[], name = 'zoo') {
    this.object.name = name;
    const layout = Array.isArray(zoo) ? (zoo as readonly ZooItem[]) : zooLayout(zoo as ZooEstate);
    const schedule = zooSchedule(layout, notes);
    const byKind = new Map<string, { item: ZooItem; timing: ZooTiming }[]>();
    layout.forEach((item, i) => byKind.set(item.kind, [...(byKind.get(item.kind) ?? []), { item, timing: schedule[i]! }]));
    const color = new Color();
    for (const [kind, items] of byKind) {
      const key = specOf(`recipe:${kind}`) ? `recipe:${kind}` : kind; // a lamp or a tree has no recipe
      if (!specOf(key)) continue;
      const swarm = new MatterSwarm(this.object, key, items.length, { time: this.time });
      swarm.mesh.name = `${name}:${kind}`;
      swarm.count = items.length;
      items.forEach(({ item: it }, i) => {
        // every piece a little lighter or darker than the next
        const h = (0.88 + 0.2 * hash(it.x * 91 + it.z * 37 + i)) * (kind.startsWith('tree_') ? 0.6 : 1); // the trees are painted for the shade of a wood
        swarm.tint(i, color.setRGB(h, h, h));
      });
      this.drawn.push({ swarm, items });
    }
  }

  /** Grows the pieces the music has built by `t`, and hops each animal on the notes of its instrument. */
  update(t: number): void {
    if (t !== this.lastT) {
      this.lastT = t;
      this.time.value = t;
      for (const { swarm, items } of this.drawn) items.forEach(({ item, timing }, i) => this.stand(swarm, i, item, timing, t));
    }
    for (const { swarm } of this.drawn) swarm.sync(); // the visitor moves even while the song is paused
  }

  private stand(swarm: MatterSwarm, i: number, item: ZooItem, timing: ZooTiming, t: number): void {
    const { grow, lift } = zooPose(timing, t);
    let [x, y, z] = [item.x, lift + (item.lift ?? 0) * grow, item.z];
    let yaw = item.yaw;
    let pitch = 0;
    let roll = 0;
    if (item.spin?.axis === 'y') yaw += item.spin.rate * t;
    else if (item.spin?.axis === 'z') {
      // turn about the axle through (x, pivot, z): the pivot stays where it is
      pitch = item.spin.rate * t;
      const pivot = (item.spin.pivot ?? 0) * grow;
      const aside = -Math.sin(pitch) * pivot;
      x -= Math.cos(yaw) * aside;
      z += Math.sin(yaw) * aside;
      y += pivot - Math.cos(pitch) * pivot;
    } else if (item.ride) {
      y += (item.ride.low + (item.ride.high - item.ride.low) * rideFraction(t, item.ride.period)) * item.size * grow;
    } else if (item.orbit) {
      // a gondola on the wheel: it rides the rim and hangs upright from `hang` above its floor
      const a = item.orbit.phase + item.orbit.rate * t;
      const along = Math.cos(a) * item.orbit.radius;
      x += Math.cos(yaw) * along;
      z -= Math.sin(yaw) * along;
      y = item.orbit.cy + Math.sin(a) * item.orbit.radius - item.size * (item.orbit.hang ?? 0.85);
    }
    if (item.car !== undefined) {
      // on the rails, once they stand; the model's foot is its lowest wheel, under the rails
      const c = coasterCar(t, item.car);
      const m = item.size / CAR_SPAN;
      x += (Math.cos(yaw) * c.x - Math.sin(yaw) * c.y) * m;
      z -= (Math.sin(yaw) * c.x + Math.cos(yaw) * c.y) * m;
      const under = CAR_UNDER * m;
      y = c.z * m - under * Math.cos(c.roll) * Math.cos(c.pitch);
      yaw += c.yaw;
      x += (Math.cos(yaw) * Math.sin(c.pitch) + Math.sin(yaw) * Math.sin(c.roll)) * under;
      z += (Math.cos(yaw) * Math.sin(c.roll) - Math.sin(yaw) * Math.sin(c.pitch)) * under;
      ({ pitch, roll } = c);
    }
    swarm.place(i, x, y, z, yaw, { span: Math.max(1e-4, item.size * grow), pitch, roll });
  }

  drawCalls(): number {
    return this.drawn.reduce((n, { swarm }) => n + swarm.drawCalls(), 0);
  }

  dispose(): void {
    for (const { swarm } of this.drawn) swarm.dispose();
  }
}
