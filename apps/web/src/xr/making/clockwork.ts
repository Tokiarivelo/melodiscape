/**
 * The stage a thing is made on: the open movement of a great clock (`engine/making/train.ts`). Its wheels go forward a tooth on each beat, a blued hand
 * goes round the dial once while the thing is made, great wheels stand in the dark around. Everything is a function of the time of the song.
 */
import {
  BufferGeometry,
  CylinderGeometry,
  ExtrudeGeometry,
  Group,
  InstancedMesh,
  LatheGeometry,
  Matrix4,
  Mesh,
  Path,
  Quaternion,
  Shape,
  SphereGeometry,
  TorusGeometry,
  Vector2,
  Vector3,
  type Material,
} from 'three';
import { layMovement, radiusOf, TOOTH, turnOf, type Wheel } from '../../engine/making/train';
import { pulseAt, tickAt } from '../../engine/making/plan';
import { metal, type MetalName } from './metals';

const TAU = Math.PI * 2;
/** Height of the top of a storey under the floor of the stage, and thickness of a wheel. */
const STOREY = [-0.098, -0.056, -0.014] as const;
const THICK = 0.016;
const PLATE_Y = -0.128;
const RIM_IN = 1.62;
const RIM_OUT = 1.86;
/** The disc the thing stands on. */
export const TABLE = 0.3;

/**
 * A wheel cut from a plate, its axis upright, a tooth at angle 0: teeth with a curved flank, a rim, spokes that widen to their ends, a hub.
 */
export function wheelGeometry(teeth: number, tooth: number, thick: number, spokes: number): BufferGeometry {
  const pitch = teeth * tooth;
  const tip = pitch + 2 * tooth * 0.95;
  const root = pitch - 2 * tooth * 1.15;
  const p = TAU / teeth;
  const outline: Vector2[] = [];
  for (let i = 0; i < teeth; i++) {
    // Angle from the middle of the tooth, in shares of the pitch, and radius.
    for (const [a, r] of [
      [-0.3, root],
      [-0.245, pitch - 0.9 * tooth],
      [-0.215, pitch],
      [-0.15, pitch + 1.25 * tooth],
      [-0.07, tip],
      [0.07, tip],
      [0.15, pitch + 1.25 * tooth],
      [0.215, pitch],
      [0.245, pitch - 0.9 * tooth],
      [0.3, root],
    ] as const) {
      const at = (i + a) * p;
      outline.push(new Vector2(Math.cos(at) * r, Math.sin(at) * r));
    }
  }
  const shape = new Shape(outline);
  const hub = Math.max(0.16 * pitch, 3.2 * tooth);
  if (spokes > 0) {
    const inner = root - 4.2 * tooth;
    const near = hub + 1.5 * tooth;
    for (let s = 0; s < spokes; s++) {
      const mid = ((s + 0.5) / spokes) * TAU;
      const half = Math.PI / spokes;
      const wide = (r: number, share: number): number => half - Math.asin(Math.min(0.9, (share * tooth) / r));
      const a = wide(inner, 2.4);
      const b = Math.max(0.04, wide(near, 2.0));
      const hole = new Path();
      const n = 12;
      for (let i = 0; i <= n; i++) {
        const t = mid - a + (2 * a * i) / n;
        const x = Math.cos(t) * inner;
        const y = Math.sin(t) * inner;
        if (i === 0) hole.moveTo(x, y);
        else hole.lineTo(x, y);
      }
      for (let i = 0; i <= 5; i++) {
        const t = mid + b - (2 * b * i) / 5;
        hole.lineTo(Math.cos(t) * near, Math.sin(t) * near);
      }
      hole.closePath();
      shape.holes.push(hole);
    }
  }
  const bevel = Math.min(0.35 * tooth, 0.2 * thick);
  const made = new ExtrudeGeometry(shape, { depth: thick - 2 * bevel, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelOffset: -bevel, bevelSegments: 1, curveSegments: 6 });
  // Drawn in x and y; laid flat, its top at 0.
  return made.rotateX(-Math.PI / 2).translate(0, bevel - thick, 0);
}

/** A piece turned on a lathe: its outline from the axis outwards and down, `[radius, height]`. */
const turned = (points: readonly (readonly [number, number])[], sides = 96): LatheGeometry => new LatheGeometry([...points].reverse().map(([r, y]) => new Vector2(r, y)), sides);

/** Something standing with its slot, seen from above: head of a screw. */
function screwGeometry(r: number): BufferGeometry {
  return turned([[0.0001, 0.35 * r], [0.16 * r, 0.35 * r], [0.17 * r, 0.62 * r], [0.82 * r, 0.62 * r], [r, 0.44 * r], [r, 0]], 28);
}

interface Turning {
  mesh: Mesh;
  wheel: Wheel;
}

export class Clockwork {
  readonly group = new Group();
  /** What stands on the table turns with it when asked to. */
  readonly table = new Group();
  private readonly turning: Turning[] = [];
  private readonly standing: { mesh: Mesh; rate: number; phase: number }[] = [];
  private readonly hand = new Group();
  private readonly balance = new Group();
  private readonly far = new Group();
  private readonly metals = new Map<MetalName, Material>();

  /** `disc`: radius of the disc the thing stands on. */
  constructor(disc = TABLE) {
    const { group } = this;
    const put = (geometry: BufferGeometry, name: MetalName, into: Group = group): Mesh => {
      const mesh = new Mesh(geometry, this.metal(name));
      mesh.castShadow = mesh.receiveShadow = true;
      into.add(mesh);
      return mesh;
    };
    put(turned([[0.0001, PLATE_Y], [RIM_IN - 0.03, PLATE_Y], [RIM_IN - 0.01, PLATE_Y + 0.02]], 160), 'plate');
    // The dial: a ring with bevelled edges, its minutes cut in blued steel and brass.
    put(turned([[RIM_IN - 0.012, PLATE_Y], [RIM_IN, -0.012], [RIM_IN + 0.014, 0], [RIM_OUT - 0.03, 0], [RIM_OUT, -0.03], [RIM_OUT + 0.03, -0.1], [RIM_OUT + 0.05, -0.3]], 200), 'dark');
    for (const r of [RIM_IN + 0.012, RIM_OUT - 0.03]) put(new TorusGeometry(r, 0.0065, 8, 200).rotateX(Math.PI / 2), 'brass');
    this.minutes();

    const wheels = layMovement();
    for (const wheel of wheels) {
      const mesh = put(wheelGeometry(wheel.teeth, TOOTH, THICK * (wheel.teeth < 24 ? 1.9 : 1), wheel.spokes), wheel.metal);
      mesh.position.set(wheel.x, STOREY[wheel.level]!, wheel.z);
      // Only the wheels on top throw a shadow that is seen.
      mesh.castShadow = wheel.level === 2;
      this.turning.push({ mesh, wheel });
    }
    for (const arbor of new Set(wheels.map((w) => w.arbor))) {
      const mine = wheels.filter((w) => w.arbor === arbor);
      const { x, z } = mine[0]!;
      if (arbor === 'great') continue;
      const top = Math.max(...mine.map((w) => STOREY[w.level]!)) + 0.012;
      put(new CylinderGeometry(0.0085, 0.0085, top - PLATE_Y, 20).translate(x, (top + PLATE_Y) / 2, z), 'steel');
      put(turned([[0.0001, 0.006], [0.006, 0.007], [0.012, 0.004], [0.0125, 0]], 28).translate(x, top, z), 'ruby');
      put(new TorusGeometry(0.0155, 0.0042, 10, 32).rotateX(Math.PI / 2).translate(x, top + 0.001, z), 'brass');
    }
    this.screws();
    this.makeBalance(put);

    // The table: a dish of steel with a rim of brass, the great wheel turning under it.
    const table = this.table;
    put(turned([[0.0001, 0], [disc - 0.02, 0], [disc - 0.012, -0.003], [disc, -0.012], [disc, -0.03], [disc - 0.02, -0.04]], 128), 'plate', table);
    put(new TorusGeometry(disc - 0.004, 0.005, 8, 128).rotateX(Math.PI / 2).translate(0, -0.005, 0), 'brass', table);
    group.add(table);

    // The hand: a leaf of blued steel that points at the minutes from outside the wheels.
    const leaf = new Shape();
    leaf.moveTo(0.98, -0.006).quadraticCurveTo(1.32, -0.03, 1.52, -0.006).lineTo(1.7, 0).lineTo(1.52, 0.006).quadraticCurveTo(1.32, 0.03, 0.98, 0.006).closePath();
    put(new ExtrudeGeometry(leaf, { depth: 0.006, bevelEnabled: true, bevelSize: 0.003, bevelThickness: 0.003, bevelSegments: 2 }).rotateX(-Math.PI / 2).translate(0, 0.016, 0), 'blued', this.hand);
    put(new SphereGeometry(0.016, 24, 16).scale(1, 0.5, 1).translate(1.7, 0.016, 0), 'ruby', this.hand);
    group.add(this.hand);

    this.stand(put);
    group.add(this.far);
  }

  private metal(name: MetalName): Material {
    let made = this.metals.get(name);
    if (!made) this.metals.set(name, (made = metal(name)));
    return made;
  }

  private many(geometry: BufferGeometry, name: MetalName, places: readonly Matrix4[]): void {
    const mesh = new InstancedMesh(geometry, this.metal(name), places.length);
    places.forEach((m, i) => mesh.setMatrixAt(i, m));
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    this.group.add(mesh);
  }

  private minutes(): void {
    const middle = (RIM_IN + RIM_OUT) / 2;
    const at = (i: number, n: number, r: number): Matrix4 =>
      new Matrix4().compose(new Vector3(Math.cos((i / n) * TAU) * r, 0, -Math.sin((i / n) * TAU) * r), new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), (i / n) * TAU), new Vector3(1, 1, 1));
    const bar = (long: number, wide: number, high: number): BufferGeometry => {
      const s = new Shape();
      s.moveTo(-long / 2, -wide / 2).lineTo(long / 2, -wide * 0.36).lineTo(long / 2, wide * 0.36).lineTo(-long / 2, wide / 2).closePath();
      return new ExtrudeGeometry(s, { depth: high, bevelEnabled: true, bevelSize: 0.002, bevelThickness: 0.003, bevelSegments: 1 }).rotateX(-Math.PI / 2).translate(0, 0.002, 0);
    };
    this.many(bar(0.13, 0.026, 0.01), 'brass', Array.from({ length: 12 }, (_, i) => at(i, 12, middle)));
    this.many(bar(0.036, 0.008, 0.004), 'steel', Array.from({ length: 60 }, (_, i) => i).filter((i) => i % 5).map((i) => at(i, 60, RIM_OUT - 0.07)));
    this.many(new CylinderGeometry(0.0035, 0.0035, 0.004, 10).translate(0, 0.002, 0), 'steel', Array.from({ length: 240 }, (_, i) => i).filter((i) => i % 4).map((i) => at(i, 240, RIM_OUT - 0.054)));
  }

  private screws(): void {
    const free = (x: number, z: number): boolean => layMovement().every((w) => Math.hypot(w.x - x, w.z - z) > w.radius + 0.06);
    const places: Matrix4[] = [];
    for (let i = 0; i < 40; i++) {
      const a = i * 2.399963;
      const r = 0.55 + 0.98 * ((i * 0.618034) % 1);
      const [x, z] = [Math.cos(a) * r, Math.sin(a) * r];
      if (free(x, z)) places.push(new Matrix4().makeRotationY(a * 3).setPosition(x, PLATE_Y, z));
    }
    this.many(screwGeometry(0.026), 'blued', places);
    this.many(new TorusGeometry(0.03, 0.004, 8, 32).rotateX(Math.PI / 2), 'brass', places);
  }

  /** The heart of a clock: a wheel that goes to and fro on a spring as thin as a hair. */
  private makeBalance(put: (g: BufferGeometry, m: MetalName, into?: Group) => Mesh): void {
    const { balance } = this;
    put(new TorusGeometry(0.17, 0.0075, 10, 96).rotateX(Math.PI / 2), 'rose', balance);
    const arm = new Shape();
    arm.moveTo(-0.168, -0.006).quadraticCurveTo(0, -0.022, 0.168, -0.006).lineTo(0.168, 0.006).quadraticCurveTo(0, 0.022, -0.168, 0.006).closePath();
    for (const a of [0, Math.PI / 2]) put(new ExtrudeGeometry(arm, { depth: 0.005, bevelEnabled: true, bevelSize: 0.0015, bevelThickness: 0.0015, bevelSegments: 1 }).rotateX(-Math.PI / 2).rotateY(a), 'rose', balance);
    for (let i = 0; i < 12; i++) {
      const a = ((i + 0.5) / 12) * TAU;
      put(new CylinderGeometry(0.0065, 0.0065, 0.014, 14).rotateZ(Math.PI / 2).translate(0.183, 0, 0).rotateY(a), i % 3 ? 'brass' : 'blued', balance);
    }
    put(turned([[0.0001, 0.02], [0.008, 0.018], [0.011, 0.006], [0.011, -0.05]], 24), 'steel', balance);
    put(new SphereGeometry(0.009, 20, 12).translate(0, 0.022, 0), 'ruby', balance);
    balance.position.set(...BALANCE);
    this.group.add(balance);
  }

  /** Great wheels upright in the dark, half under the floor. */
  private stand(put: (g: BufferGeometry, m: MetalName, into?: Group) => Mesh): void {
    const rows: readonly (readonly [number, number, number, number, MetalName, number])[] = [
      // way, distance, teeth, height, metal, turn
      [20, 5.4, 88, 0.5, 'brass', 1],
      [63, 6.3, 64, 1.7, 'steel', -1.3],
      [118, 5.8, 104, 0.2, 'rose', 0.8],
      [165, 5.2, 60, 1.2, 'brass', -1.4],
      [212, 6.1, 96, 0.4, 'steel', 0.9],
      [258, 5.4, 72, 1.5, 'brass', -1.2],
      [312, 6.0, 110, 0.1, 'rose', 0.75],
    ];
    for (const [way, away, teeth, high, name, rate] of rows) {
      const holder = new Group();
      const mesh = put(wheelGeometry(teeth, 0.0165, 0.13, teeth > 90 ? 8 : 6), name, holder);
      mesh.castShadow = false;
      put(turned([[0.0001, 0.1], [0.05, 0.09], [0.13, 0.05], [0.15, 0]], 40), 'ruby', holder);
      holder.rotation.set(Math.PI / 2, 0, 0, 'YXZ');
      const a = (way * Math.PI) / 180;
      holder.position.set(Math.cos(a) * away, high, -Math.sin(a) * away);
      holder.rotation.y = Math.atan2(-holder.position.x, -holder.position.z);
      this.far.add(holder);
      this.standing.push({ mesh, rate, phase: way });
    }
  }

  /** `t`: time of the song; `share`: how much of the making is done; `beats` of the song. */
  update(t: number, share: number, beats: readonly number[]): void {
    const tick = tickAt(beats, t);
    // Two teeth of the great wheel for a beat.
    const turn = (tick * 2 * TAU) / 96;
    for (const { mesh, wheel } of this.turning) mesh.rotation.y = turnOf(wheel, turn);
    this.table.rotation.y = turn;
    this.hand.rotation.y = Math.PI / 2 - share * TAU;
    for (const { mesh, rate, phase } of this.standing) mesh.rotation.y = phase + rate * (tick * 0.055 + t * 0.03);
    this.balance.rotation.y = 2.4 * Math.sin((tick + 0.5) * Math.PI) + 0.25 * pulseAt(beats, t);
  }

  /** The wheels in the dark stay behind the work when the camera stands further back (a phone held upright). */
  spread(k: number): void {
    this.far.scale.set(k, 1, k);
  }

  dispose(): void {
    this.group.removeFromParent();
    this.group.traverse((node) => (node as Mesh).geometry?.dispose());
    for (const material of this.metals.values()) material.dispose();
  }
}

/** Where the balance swings: in the free place in front, over the lower wheels. */
const BALANCE: [number, number, number] = [0.98, 0.012, 0.66];
export { radiusOf };
