/**
 * The transit of a city: elevated metro lines with trains that serve their stations, and a cable car across the roofs.
 * Static geometry (viaducts, pylons, cables) is one mesh and its panes. Every surface has its matter (`matter-shading.ts`). The rolling stock are authored models (`build_transit.py`):
 * a metro train is a cab car at each end of a middle car, a cabin hangs from its sheave carriage on the rope. Until a
 * model has loaded (or when it cannot) a simple procedural body stands in. Everything moves from the pure functions of
 * `engine/transit.ts`, so a seek or a pause shows the same picture.
 */
import { Color, Euler, InstancedMesh, Matrix4, Mesh, MeshStandardMaterial, Object3D, Quaternion, Vector3, type BufferGeometry, type Material } from 'three';
import type { City } from '@/engine/city';
import { CABIN_SIZE, cabinAt, cableCar, CAR_LENGTH, RAIL_TOP, TRACK_OFFSET, loopFrame, loopTrainAt, LOOP_TRAINS, metroLines, metroLoop, trainAt, type CableCar, type LoopLine, type RailLine } from '@/engine/transit';
import { fitModel, loadModelGeometry, MODELS } from '../shapes/model-catalog';
import { qualityStore } from '../quality-tier';
import { LOD_REACH, LodTwins } from '../shapes/lod-twins';
import { tiledMeshes } from '../shapes/tiled-mesh';
import { modelDetailOf } from '../shapes/lod';
import type { PartPalette } from '../shapes/node-builder';
import type { ShapeRecipe } from '../shapes/recipe-builder';
import { cabinFromRecipe, tieFromRecipe, trainFromRecipe } from '../shapes/transit-recipes';
import { buildCabinGeometry, buildTrainGeometry, CABIN_COLORS, LINE_COLOR, loopTieMatrices, tieMatrices } from '../shapes/transit-geometry';
import { buildSleeperGeometry, buildTransitGeometry, sleeperPlaces } from '../shapes/transit-structure';
import { addMatter, glassMaterial, hasMatter, splitGlass } from '../shapes/matter-shading';
import { isRidden, railTime, riddenVersion } from './ridden';

export interface TransitOptions {
  /** Metro lines (a literal city); the cable car is in every town and city. */
  readonly metro: boolean;
  /** Recipes of the template: a `train` or a `cabin` replaces the built-in shape (and the authored model). */
  readonly recipes?: readonly ShapeRecipe[];
  readonly palette?: PartPalette;
}

/** Length (m) of the authored car and cabin, and metres per transit unit of the fixed structure: the grain of the matters keeps its size. */
const CAR_METRES = 12;
const CABIN_METRES = 2.55;
const TRACK_METRES = CAR_METRES / CAR_LENGTH;
/** Where the rope passes through the carriage of the authored cabin, below its top (share of the cabin's length). */
const ROPE_IN_CARRIAGE = 0.16 / CABIN_METRES;
const UP = new Vector3(0, 1, 0);

export class TransitView {
  readonly object = new Object3D();
  private readonly lines: readonly RailLine[];
  private readonly loops: readonly LoopLine[];
  private readonly car: CableCar | null;
  private readonly material = new MeshStandardMaterial({ vertexColors: true, roughness: 0.55, metalness: 0.1 });
  /** The matters of the authored cars (the `livery` faces take the colour of the line), of the cabins and of the structure, and the panes of all. */
  private readonly matters: MeshStandardMaterial[] = [];
  private readonly glass = glassMaterial();
  private readonly meshes: Array<Mesh | InstancedMesh> = [];
  private readonly trains: Array<{ id: RailLine['id']; line?: RailLine; loop?: LoopLine; index: number }> = [];
  private placeholderTrains: InstancedMesh | null = null;
  private placeholderCabins: InstancedMesh | null = null;
  private heads: InstancedMesh | null = null;
  private cars: InstancedMesh | null = null;
  private cabins: InstancedMesh | null = null;
  private readonly m = new Matrix4();
  private readonly q = new Quaternion();
  private readonly swing = new Quaternion();
  private readonly pos = new Vector3();
  private readonly one = new Vector3(1, 1, 1);
  private readonly scale = new Vector3();
  private readonly tilt = new Euler();
  private lastT = Number.NaN;
  private riddenSeen = -1;
  private disposed = false;
  private readonly twins: LodTwins[] = [];
  /** Scale of the metro and the cable car of this city (`City.transitScale`). */
  private readonly k: number;

  constructor(city: City, options: TransitOptions) {
    this.object.name = 'transit';
    this.k = city.transitScale;
    this.lines = options.metro ? metroLines(city) : [];
    const loop = options.metro ? metroLoop(city) : null;
    this.loops = loop ? [loop] : [];
    this.car = cableCar(city);
    if (this.lines.length === 0 && this.loops.length === 0 && !this.car) return;
    const tie = this.lines.length > 0 || this.loops.length > 0 ? tieFromRecipe(options.recipes ?? [], options.palette) : null;
    // Headset tier: no sleepers on the viaducts (thousands of tiny boxes, a tenth of the city's triangles).
    const [solid, panes] = splitGlass(buildTransitGeometry(this.lines, this.car, this.k, city.rail, this.loops));
    const metre = this.k / TRACK_METRES;
    for (const mesh of tiledMeshes(solid, this.matter(TRACK_METRES / this.k), [{ from: LOD_REACH[qualityStore.quality][1] * metre, thin: 0.15 * metre }, { from: 1000 * metre, thin: 1.5 * metre }])) {
      mesh.name = 'transit:fixed';
      this.add(mesh);
    }
    if (panes) {
      const glazing = new Mesh(panes, this.glass);
      glazing.name = 'transit:fixed-glass';
      glazing.frustumCulled = false;
      this.add(glazing);
    }
    if (qualityStore.quality !== 'low') {
      if (tie) this.addTies(tie, city);
      else this.addSleepers(city);
    }
    for (const line of this.lines) for (const index of [0, 1]) this.trains.push({ id: line.id, line, index });
    for (const l of this.loops) for (let index = 0; index < LOOP_TRAINS; index += 1) this.trains.push({ id: l.id, loop: l, index });
    if (this.trains.length > 0) {
      const edited = trainFromRecipe(options.recipes ?? [], options.palette);
      this.placeholderTrains = new InstancedMesh(edited ?? buildTrainGeometry(), this.material, this.trains.length);
      this.placeholderTrains.name = 'transit:trains';
      this.placeholderTrains.frustumCulled = false;
      this.trains.forEach(({ id }, i) => this.placeholderTrains!.setColorAt(i, LINE_COLOR[id]));
      this.add(this.placeholderTrains);
      if (!edited) void Promise.all([loadModelGeometry('recipe:metro_head', undefined, modelDetailOf(qualityStore.quality)), loadModelGeometry('recipe:metro_car', undefined, modelDetailOf(qualityStore.quality))]).then(([head, car]) => {
        if (!head || !car || this.disposed) return;
        const count = this.trains.length;
        this.heads = this.stock('transit:heads', fit(head, 'recipe:metro_head'), count * 2, CAR_METRES);
        this.cars = this.stock('transit:cars', fit(car, 'recipe:metro_car'), count, CAR_METRES);
        this.trains.forEach(({ id }, i) => {
          this.heads!.setColorAt(i * 2, LINE_COLOR[id]);
          this.heads!.setColorAt(i * 2 + 1, LINE_COLOR[id]);
          this.cars!.setColorAt(i, LINE_COLOR[id]);
        });
        this.hide(this.placeholderTrains);
        this.lastT = Number.NaN;
      });
    }
    if (this.car) {
      const editedCabin = cabinFromRecipe(options.recipes ?? [], options.palette);
      this.placeholderCabins = new InstancedMesh(editedCabin ?? buildCabinGeometry(), this.material, 2);
      this.placeholderCabins.name = 'transit:cabins';
      this.placeholderCabins.frustumCulled = false;
      CABIN_COLORS.forEach((c, i) => this.placeholderCabins!.setColorAt(i, c));
      this.add(this.placeholderCabins);
      if (!editedCabin) void loadModelGeometry('recipe:cable_cabin', undefined, modelDetailOf(qualityStore.quality)).then((raw) => {
        if (!raw || this.disposed) return;
        const geometry = fit(raw, 'recipe:cable_cabin');
        geometry.computeBoundingBox();
        geometry.translate(0, ROPE_IN_CARRIAGE - geometry.boundingBox!.max.y, 0); // the origin is where the rope runs through the carriage
        this.cabins = this.stock('transit:cabin-models', geometry, 2, CABIN_METRES);
        CABIN_COLORS.forEach((c, i) => this.cabins!.setColorAt(i, c));
        this.hide(this.placeholderCabins);
        this.lastT = Number.NaN;
      });
    }
  }

  /** The concrete sleepers of every track, one instanced draw call. */
  private addSleepers(city: City): void {
    const all = [...this.lines, ...this.loops].flatMap((line) => sleeperPlaces(line, city.rail, this.k));
    if (all.length === 0) return;
    const mesh = new InstancedMesh(buildSleeperGeometry(city.rail), this.matter(TRACK_METRES / this.k), all.length);
    mesh.name = 'transit:sleepers';
    mesh.frustumCulled = false;
    all.forEach((p, i) => mesh.setMatrixAt(i, this.m.compose(this.pos.set(p.x, p.y, p.z), this.q.setFromAxisAngle(UP, p.yaw), this.scale.setScalar(this.k))));
    this.add(mesh);
  }

  /** The sleepers of the `rail_tie` recipe: one instanced draw call for every line. */
  private addTies(geometry: BufferGeometry, city: City): void {
    const all = [...this.lines.flatMap((line) => tieMatrices(line, city.rail, this.k).map((t) => ({ ...t, yaw: 0 }))), ...this.loops.flatMap((l) => loopTieMatrices(l, city.rail, this.k))];
    const mesh = new InstancedMesh(geometry, this.material, all.length);
    mesh.name = 'transit:ties';
    mesh.frustumCulled = false;
    const m = new Matrix4();
    all.forEach((t, i) => mesh.setMatrixAt(i, m.compose(new Vector3(t.x, t.y, t.z), new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), t.yaw), new Vector3(t.sx, t.sy, t.sz))));
    mesh.instanceMatrix.needsUpdate = true;
    this.add(mesh);
  }

  /** A lit material that knows the matters; `metres` = the real length of one unit of its geometry. */
  private matter(metres: number): MeshStandardMaterial {
    const material = new MeshStandardMaterial({ vertexColors: true });
    addMatter(material, { metres, liveryOnly: true });
    this.matters.push(material);
    return material;
  }

  private stock(name: string, raw: BufferGeometry, count: number, metres: number): InstancedMesh {
    if (hasMatter(raw)) { // drawn at the detail its distance deserves, and only in the picture
      const source = new InstancedMesh(raw, this.material, count);
      source.name = name;
      source.frustumCulled = false;
      for (let i = 0; i < count; i += 1) source.setColorAt(i, new Color(1, 1, 1));
      this.add(source);
      const [solid, glass] = splitGlass(raw);
      this.twins.push(new LodTwins(source, [{ geometry: solid, material: this.matter(metres) }, ...(glass ? [{ geometry: glass, material: this.glass, glass: true }] : [])], metres, LOD_REACH[qualityStore.quality], this.object));
      return source;
    }
    const [geometry, panes] = splitGlass(raw);
    const make = (g: BufferGeometry, material: MeshStandardMaterial, label: string): InstancedMesh => {
      const mesh = new InstancedMesh(g, material, count);
      mesh.name = label;
      mesh.frustumCulled = false;
      this.add(mesh);
      return mesh;
    };
    const mesh = make(geometry, this.material, name);
    for (let i = 0; i < count; i += 1) mesh.setColorAt(i, new Color(1, 1, 1));
    if (panes) {
      const glass = make(panes, this.glass, `${name}-glass`);
      glass.instanceMatrix = mesh.instanceMatrix; // the panes ride with their car
    }
    return mesh;
  }

  private hide(mesh: InstancedMesh | null): void {
    if (mesh) mesh.visible = false;
  }

  private add(mesh: Mesh | InstancedMesh): void {
    this.meshes.push(mesh);
    this.object.add(mesh);
  }

  drawCalls(): number {
    return [...this.meshes, ...this.twins.flatMap((w) => w.meshes)].filter((m) => m.visible && (m.material as Material).visible).length;
  }

  update(t: number): void {
    if (t !== this.lastT || this.riddenSeen !== riddenVersion()) this.move(t);
    for (const twins of this.twins) twins.sync();
  }

  /** Where every train and cabin is at `t`. */
  private move(t: number): void {
    this.lastT = t;
    this.riddenSeen = riddenVersion();
    // The car or the cabin the ride view sits in shrinks to nothing: its inside stands in its place.
    const size = (x: number, z: number, full: number): number => (isRidden(x, z, t) ? 0 : full);
    this.trains.forEach(({ line, loop, index }, i) => {
      if (loop) {
        // On the ring the cars follow the curve: each car sits at its own arc position and turns with the track.
        const head = loopTrainAt(loop, index, railTime('loop', index, t)).s;
        const k = this.k;
        if (this.heads && this.cars) {
          [CAR_LENGTH * k, 0, -CAR_LENGTH * k].forEach((offset, part) => {
            const f = loopFrame(loop, head + offset);
            this.q.setFromAxisAngle(UP, -f.angle + (part === 2 ? Math.PI : 0));
            this.m.compose(this.pos.set(f.x, (loop.height + RAIL_TOP) * k, f.z), this.q, this.scale.setScalar(size(f.x, f.z, CAR_LENGTH * k)));
            if (part === 1) this.cars!.setMatrixAt(i, this.m);
            else this.heads!.setMatrixAt(i * 2 + (part === 0 ? 0 : 1), this.m);
          });
        } else if (this.placeholderTrains) {
          const f = loopFrame(loop, head);
          this.q.setFromAxisAngle(UP, -f.angle);
          this.m.compose(this.pos.set(f.x, (loop.height + RAIL_TOP) * k, f.z), this.q, this.scale.setScalar(k));
          this.placeholderTrains.setMatrixAt(i, this.m);
        }
        return;
      }
      if (!line) return;
      const tr = trainAt(line, index, railTime(`metro-${line.id}`, index, t));
      const along = line.axis === 'x';
      const across = line.at + tr.side * TRACK_OFFSET * this.k; // each direction on its own track
      const yaw = along ? (tr.dir > 0 ? 0 : Math.PI) : tr.dir > 0 ? -Math.PI / 2 : Math.PI / 2;
      if (this.heads && this.cars) {
        // cab car in front, middle car, cab car behind turned round; the cars touch end to end
        const k = this.k;
        const front = [CAR_LENGTH * k, 0, -CAR_LENGTH * k] as const;
        front.forEach((offset, part) => {
          const u = tr.u + tr.dir * offset;
          this.q.setFromAxisAngle(UP, yaw + (part === 2 ? Math.PI : 0));
          const x = along ? u : across;
          const z = along ? across : u;
          this.m.compose(this.pos.set(x, (line.height + RAIL_TOP) * k, z), this.q, this.scale.setScalar(size(x, z, CAR_LENGTH * k)));
          if (part === 1) this.cars!.setMatrixAt(i, this.m);
          else this.heads!.setMatrixAt(i * 2 + (part === 0 ? 0 : 1), this.m);
        });
      } else if (this.placeholderTrains) {
        this.q.setFromAxisAngle(UP, yaw);
        this.m.compose(this.pos.set(along ? tr.u : across, (line.height + RAIL_TOP) * this.k, along ? across : tr.u), this.q, this.scale.setScalar(this.k));
        this.placeholderTrains.setMatrixAt(i, this.m);
      }
    });
    for (const mesh of [this.heads, this.cars, this.placeholderTrains]) if (mesh) mesh.instanceMatrix.needsUpdate = true;
    if (this.car) {
      const target = this.cabins ?? this.placeholderCabins;
      if (target) {
        for (const index of [0, 1] as const) {
          const c = cabinAt(this.car, index, railTime('cable', index, t));
          // turned along the rope, swinging across it a little more than along it, from the pivot under the grip
          this.q.setFromAxisAngle(UP, -Math.atan2(c.tz, c.tx)).multiply(this.swing.setFromEuler(this.tilt.set(c.sway, 0, c.sway * 0.4)));
          this.m.compose(this.pos.set(c.x, c.y, c.z), this.q, this.scale.setScalar(size(c.x, c.z, this.cabins ? CABIN_SIZE * this.k : this.k)));
          target.setMatrixAt(index, this.m);
        }
        target.instanceMatrix.needsUpdate = true;
      }
    }
  }

  dispose(): void {
    this.disposed = true;
    for (const twins of this.twins) twins.dispose();
    for (const mesh of this.meshes) {
      mesh.geometry.dispose();
      if ((mesh as InstancedMesh).isInstancedMesh) (mesh as InstancedMesh).dispose();
    }
    this.material.dispose();
    this.glass.dispose();
    for (const material of this.matters) material.dispose();
  }
}

/** A model fitted so its longest horizontal side is 1 (the instance scale then gives its length in plate metres). */
function fit(raw: BufferGeometry, kind: string): BufferGeometry {
  return fitModel(raw, MODELS[kind]!, 1, 1);
}
