/**
 * Any model of the worlds (a villa, a car, a lighthouse) taken to pieces and built again by a song. A model is one mesh; its solids are found again by
 * the points they share, each gets the chapter of its trade (`engine/making/assembly.ts`) and a landing time, and the graphics card flies them.
 * A vehicle comes with a second file, its inside (`engine/making/machines.ts`): then every part is a real one, and only a skin as long as a ship or a wing
 * is cut, in sheets.
 */
import { Box3, BufferAttribute, BufferGeometry, DoubleSide, FrontSide, Group, Mesh, MeshDepthMaterial, MeshStandardMaterial, RGBADepthPacking, Vector3, Color, type IUniform, type Material } from 'three';
import { ASSEMBLY_CHAPTERS, chapterOf, FLIGHT_S, openAt, type AssemblyKind, type Opening } from '../../engine/making/assembly';
import { strokes } from '../../engine/making/calendar';
import type { Machine, Trade } from '../../engine/making/machines';
import { LEAVES_S, RUNS, stepOf, type Way, type Whole } from '../../engine/making/mechanics';
import type { MakingPlan } from '../../engine/making/plan';
import type { ForgeStageSpec } from '../../engine/forge/types';
import { lodGeometries } from '../shapes/lod-twins';
import { addMatter, glassMaterial, leafShadowMaterial, LOD_ATTRIBUTE, MATTER, MATTER_ATTRIBUTE, ROOM_ATTRIBUTE, splitGlass, STEP_ATTRIBUTE } from '../shapes/matter-shading';
import { sparksAt, type Assembly, type Mark } from './assembly';
import type { Sprays } from './sprays';

/** A solid with more triangles than this, or wider than this share of the whole, comes in several plates. */
const LARGE_TRIANGLES = 900;
const PLATE = 0.17;
/** Of a wide thing, this much of its diagonal is one unit of the stage. */
const WIDE = 0.68;
/** Bursts of sparks for the whole making. */
const BURSTS = 170;

/** The least and the most of the lamps a thing is given, and the light given back that is well lit by all of them. */
const BEARS = [0.55, 1.15] as const;
const MIDDLE_TONE = 0.24;
/** A panel or a seat of a vehicle: its length and its width in metres (a joint or a bar is long, not wide), and the share of the chapter they take. */
const LARGE_M = [0.55, 0.3] as const;
const LARGE_SHARE = 0.72;
/** Of a machine longer than a car, a large piece is larger too. */
const CAR_M = 4.6;
const sides = (min: Vector3, max: Vector3): [number, number, number] => max.clone().sub(min).toArray().sort((a, b) => a - b) as [number, number, number];
const isLarge = (s: Solid, scale: number): boolean => {
  const [, wide, long] = sides(s.min, s.max);
  return long > LARGE_M[0] * scale && wide > LARGE_M[1] * scale;
};
const NAMES = Object.fromEntries(Object.entries(MATTER).map(([name, n]) => [n, name])) as Record<number, string>;

/** Points at the same place are one point; solids that share a point are one solid. Answers the solid of each triangle. */
export function solidsOf(geometry: BufferGeometry, step: number): Int32Array {
  const place = geometry.getAttribute('position');
  const index = geometry.index!;
  const known = new Map<number, number>();
  const up: number[] = [];
  const point = new Int32Array(place.count);
  const key = (v: number): number => Math.round(v / step) + 65536;
  for (let i = 0; i < place.count; i++) {
    // 17 bits each: exact in a double.
    const k = (key(place.getX(i)) * 131072 + key(place.getY(i))) * 131072 + key(place.getZ(i));
    let id = known.get(k);
    if (id === undefined) {
      id = up.length;
      up.push(id);
      known.set(k, id);
    }
    point[i] = id;
  }
  const find = (a: number): number => {
    while (up[a] !== a) a = up[a] = up[up[a]!]!;
    return a;
  };
  for (let i = 0; i < index.count; i += 3) {
    const a = find(point[index.getX(i)]!);
    up[find(point[index.getX(i + 1)]!)] = a;
    up[find(point[index.getX(i + 2)]!)] = a;
  }
  return Int32Array.from({ length: index.count / 3 }, (_, i) => find(point[index.getX(i * 3)]!));
}

/** A skin as long as a ship or a wing, cut in sheets of `sheet` metres: the numbers of `ids` are given again. Masts and rails stay whole. */
function inSheets(geometry: BufferGeometry, ids: Int32Array, sheet: number): void {
  const place = geometry.getAttribute('position');
  const index = geometry.index!;
  const p = new Vector3();
  const boxes = new Map<number, Box3>();
  ids.forEach((id, i) => {
    let box = boxes.get(id);
    if (!box) boxes.set(id, (box = new Box3()));
    for (let k = 0; k < 3; k++) box.expandByPoint(p.fromBufferAttribute(place, index.getX(i * 3 + k)));
  });
  const wide = new Set([...boxes].filter(([, { min, max }]) => sides(min, max)[2] > 1.6 * sheet && sides(min, max)[1] > 0.5 * sheet).map(([id]) => id));
  const names = new Map<string, number>();
  let next = ids.reduce((a, b) => Math.max(a, b), 0) + 1;
  ids.forEach((id, i) => {
    if (!wide.has(id)) return;
    const c = new Vector3();
    for (let k = 0; k < 3; k++) c.add(p.fromBufferAttribute(place, index.getX(i * 3 + k)));
    const { min } = boxes.get(id)!;
    c.divideScalar(3).sub(min).divideScalar(sheet);
    const name = `${id}/${Math.floor(c.x)}/${Math.floor(c.y)}/${Math.floor(c.z)}`;
    let mine = names.get(name);
    if (mine === undefined) names.set(name, (mine = next++));
    ids[i] = mine;
  });
}

/** The middle of the surface of some triangles: the hub of a screw, however many blades it has. */
function heartOf(geometry: BufferGeometry, triangles: readonly number[]): Vector3 {
  const place = geometry.getAttribute('position');
  const index = geometry.index!;
  const [a, b, c, sum] = [new Vector3(), new Vector3(), new Vector3(), new Vector3()];
  let area = 0;
  for (const t of triangles) {
    a.fromBufferAttribute(place, index.getX(t * 3));
    b.fromBufferAttribute(place, index.getX(t * 3 + 1));
    c.fromBufferAttribute(place, index.getX(t * 3 + 2));
    const middle = a.clone().add(b).add(c).divideScalar(3);
    const s = b.sub(a).cross(c.sub(a)).length();
    sum.addScaledVector(middle, s);
    area += s;
  }
  return sum.divideScalar(Math.max(1e-9, area));
}

/** The box of an inside, without the stands that go. */
function gearBox(file: BufferGeometry): Box3 {
  const box = new Box3();
  const place = file.getAttribute('position');
  const step = file.getAttribute(STEP_ATTRIBUTE);
  const p = new Vector3();
  for (let i = 0; i < place.count; i++) if (((Math.round(step.getX(i)) % 10000) & 7) < 6) box.expandByPoint(p.fromBufferAttribute(place, i));
  return box;
}

const gap = (p: { getX(i: number): number; getY(i: number): number; getZ(i: number): number }, a: number, b: number): number => Math.hypot(p.getX(a) - p.getX(b), p.getY(a) - p.getY(b), p.getZ(a) - p.getZ(b));

interface Solid {
  triangles: number[];
  min: Vector3;
  max: Vector3;
  matter: number;
  chapter: number;
  order: number;
  lands: number;
  /** A vehicle whose inside is known: how the piece comes, where it goes when all opens. */
  way?: Way;
  apart?: readonly [number, number, number];
  /** What it turns round, when that is not the middle of its box: three blades are not as wide on both sides. */
  hub?: Vector3;
}

/** The inside of a vehicle, and how its trade puts it together. */
export interface Gear {
  readonly machine: Machine;
  readonly file: BufferGeometry;
}

const pivotOf = (s: Solid): Vector3 => s.hub?.clone() ?? s.min.clone().add(s.max).multiplyScalar(0.5);
/** A thing cut in plates has neither stands nor engine. */
const NONE = { leaves: { frame: Infinity, wheels: Infinity }, starts: { alone: Infinity, with: 0, driven: Infinity } } as const;

/** Share of the lamps a thing bears, from the light its outside gives back: its coachwork for a vehicle, all but its panes for the others. */
function bearing(geometry: BufferGeometry, kind: AssemblyKind, paint: Color | null): number {
  const [at, colour, matter, index] = [geometry.getAttribute('position'), geometry.getAttribute('color'), geometry.getAttribute(MATTER_ATTRIBUTE), geometry.index!];
  if (!colour || !matter) return 1;
  const [a, b, c, tint] = [new Vector3(), new Vector3(), new Vector3(), new Color()];
  let sum = 0;
  let area = 0;
  for (let i = 0; i < index.count; i += 3) {
    const v = index.getX(i);
    const of = NAMES[Math.round(matter.getX(v))];
    if (kind === 'vehicle' ? of !== 'paint' && of !== 'livery' : of === 'glass' || of === 'lamp' || of === 'glow') continue;
    a.fromBufferAttribute(at, v);
    b.fromBufferAttribute(at, index.getX(i + 1)).sub(a);
    c.fromBufferAttribute(at, index.getX(i + 2)).sub(a);
    const s = b.cross(c).length();
    tint.setRGB(colour.getX(v), colour.getY(v), colour.getZ(v));
    if (paint && of === 'livery') tint.multiply(paint);
    sum += s * (0.21 * tint.r + 0.72 * tint.g + 0.07 * tint.b);
    area += s;
  }
  return area > 0 ? Math.min(BEARS[1], Math.max(BEARS[0], Math.sqrt(MIDDLE_TONE / Math.max(1e-3, sum / area)))) : 1;
}

/** Two meshes as one, with what both need to be drawn; what one of them does not say is 0. */
function joined(a: BufferGeometry, b: BufferGeometry): BufferGeometry {
  const [na, nb] = [a.getAttribute('position').count, b.getAttribute('position').count];
  const made = new BufferGeometry();
  for (const name of Object.keys(a.attributes)) {
    const [one, two] = [a.getAttribute(name), b.getAttribute(name)];
    const size = one.itemSize;
    const data = new Float32Array((na + nb) * size);
    for (let i = 0; i < na; i++) for (let k = 0; k < size; k++) data[i * size + k] = one.getComponent(i, k);
    if (two) for (let i = 0; i < nb; i++) for (let k = 0; k < size; k++) data[(na + i) * size + k] = k < two.itemSize ? two.getComponent(i, k) : 1;
    made.setAttribute(name, new BufferAttribute(data, size));
  }
  const index = new Uint32Array(a.index!.count + b.index!.count);
  for (let i = 0; i < a.index!.count; i++) index[i] = a.index!.getX(i);
  for (let i = 0; i < b.index!.count; i++) index[a.index!.count + i] = b.index!.getX(i) + na;
  made.setIndex(new BufferAttribute(index, 1));
  return made;
}

const MOVE = /* glsl */ `
uniform float uAt; uniform float uOpen; uniform vec3 uMiddle; uniform float uSpan;
attribute float aLands; attribute vec3 aPivot;
#ifdef CUT_KNOWN
// Metres and turns of the way in; metres when all opens; when a stand leaves, when the engine runs, turns a second round x and round z.
attribute vec4 aWay; attribute vec3 aApart; attribute vec4 aRuns;
#endif
mat3 cutTurn(vec3 u, float a) {
  float s = sin(a), co = cos(a), q = 1.0 - co;
  return mat3(co + u.x * u.x * q, u.y * u.x * q + u.z * s, u.z * u.x * q - u.y * s,
              u.x * u.y * q - u.z * s, co + u.y * u.y * q, u.z * u.y * q + u.x * s,
              u.x * u.z * q + u.y * s, u.y * u.z * q - u.x * s, co + u.z * u.z * q);
}
mat3 cutTurned = mat3(1.0); vec3 cutAway = vec3(0.0); float cutShown = 1.0; bool cutStill = false;
void cutFlight() {
  float k = (uAt - aLands) / ${FLIGHT_S.toFixed(2)} + 1.0;
  float c = clamp(k, 0.0, 1.0);
  float away = 0.82 * pow(1.0 - c, 2.6) + 0.18 * (1.0 - c);
  cutShown = step(0.0, k) * min(1.0, k / 0.22);
#ifdef CUT_KNOWN
  float gone = smoothstep(aRuns.x, aRuns.x + ${LEAVES_S.toFixed(2)}, uAt);
  float far = away + gone * gone;
  cutShown = step(0.0, k) * mix(0.55, 1.0, min(1.0, k / 0.3)) * (1.0 - step(0.999, gone));
  cutAway = aWay.xyz * far + aApart * uOpen;
  vec3 axis = normalize(aWay.xyz + vec3(0.0, 1e-5, 0.0));
  float turn = away * aWay.w * 6.2831853;
  float since = max(0.0, uAt - aRuns.y) * 6.2831853;
  if (aRuns.z != 0.0 && aRuns.w != 0.0) { axis = vec3(0.0, 1.0, 0.0); turn = aRuns.z * since; }
  else if (aRuns.z != 0.0) { axis = vec3(1.0, 0.0, 0.0); turn = aRuns.z * since; }
  else if (aRuns.w != 0.0) { axis = vec3(0.0, 0.0, 1.0); turn = aRuns.w * since; }
  cutTurned = cutTurn(axis, turn);
  cutStill = far == 0.0 && turn == 0.0 && uOpen == 0.0;
#else
  float who = fract(aLands * 7.31 + aPivot.x * 3.7 + aPivot.z * 1.9);
  vec3 out3 = aPivot - uMiddle;
  vec2 way = normalize(out3.xz + vec2(1e-4, 0.0));
  // Down a wide spiral: from the side it belongs to, higher than its place.
  float swirl = away * (0.9 + 0.8 * who);
  mat2 round2 = mat2(cos(swirl), sin(swirl), -sin(swirl), cos(swirl));
  vec3 there = vec3(way * (0.55 + 0.35 * who), 0.0).xzy;
  vec3 from = vec3(round2 * (out3.xz + there.xz * uSpan * away) - out3.xz, uSpan * (0.55 + 0.4 * who) * away).xzy;
  cutAway = from + uOpen * (out3 * vec3(0.62, 0.95, 0.62) + vec3(0.0, uSpan * 0.03, 0.0));
  float a = away * (2.0 + 2.5 * who) * (who > 0.5 ? 1.0 : -1.0) + uOpen * 0.22 * (who - 0.5);
  vec3 u = normalize(vec3(who - 0.5, 0.8, fract(who * 9.7) - 0.5));
  cutTurned = cutTurn(u, a);
  cutStill = away == 0.0 && uOpen == 0.0;
#endif
}
// Two sheets of one skin share their edge: once home, each point is where the file says, or the light comes through between them.
vec3 cutPlace(vec3 p) { return cutStill ? p : cutShown <= 0.0 ? vec3(0.0, -1e4, 0.0) : aPivot + cutTurned * (p - aPivot) * cutShown + cutAway; }
`;

export class CutAssembly implements Assembly {
  readonly group = new Group();
  readonly size: Vector3;
  readonly chapters: readonly ForgeStageSpec[];
  readonly marks: Mark[] = [];
  whole = false;
  private readonly solids: Solid[];
  private readonly geometry: BufferGeometry;
  private readonly unit: number;
  private readonly trade: Trade | null;
  private readonly scale: number;
  private readonly materials: Material[] = [];
  private readonly parts: BufferGeometry[] = [];
  private readonly at: IUniform<number> = { value: 0 };
  private readonly open: IUniform<number> = { value: 0 };
  private readonly foot: Vector3;
  private openings: readonly Opening[] = [];
  private readonly bears: number;
  private madeAt = Infinity;
  private spans: MakingPlan['stages'] | null = null;
  private sparks: Sprays | null = null;

  /** `file`: a model of `apps/web/public/models` that carries its matters; `paint`: the colour of what an instance paints there (the body of a car). */
  constructor(
    file: BufferGeometry,
    kind: AssemblyKind,
    private readonly paint: Color | null = null,
    private readonly gear: Gear | null = null,
  ) {
    let full = file.hasAttribute(LOD_ATTRIBUTE) ? lodGeometries(file)[0] : file;
    full.computeBoundingBox();
    const box = full.boundingBox!.clone();
    this.trade = gear?.machine.trade ?? null;
    // What hangs under a hull (a screw, a rudder) or over a cabin (a rotor) counts; the stands do not.
    if (gear) box.union(gearBox(gear.file));
    const size = box.getSize(new Vector3());
    this.scale = Math.max(1, Math.max(size.x, size.y, size.z) / CAR_M);
    const wide = Math.hypot(size.x, size.z);
    this.unit = 1 / Math.max(size.y, WIDE * wide);
    this.size = size.clone().multiplyScalar(this.unit);
    this.foot = new Vector3((box.min.x + box.max.x) / 2, box.min.y, (box.min.z + box.max.z) / 2);
    this.bears = bearing(full, kind, paint);
    if (gear) {
      this.chapters = gear.machine.trade.chapters;
      const own = this.known(full, gear, { min: box.min.toArray(), max: box.max.toArray(), flank: 0.5 * wide });
      full = own.geometry;
      this.solids = own.solids;
    } else {
      this.chapters = ASSEMBLY_CHAPTERS[kind];
      this.solids = this.takeApart(full, kind, box.min.y, size, wide);
    }
    this.geometry = this.dealt(full);
    this.group.scale.setScalar(this.unit);
    this.dress();
  }

  /** A vehicle and its running gear: the solids of its model with the trade of each, the parts of the gear as they are told. */
  private known(model: BufferGeometry, { machine: { trade, sheet }, file }: Gear, size: Whole): { geometry: BufferGeometry; solids: Solid[] } {
    const place = model.getAttribute('position');
    const matter = model.getAttribute(MATTER_ATTRIBUTE);
    const index = model.index!;
    const ids = solidsOf(model, Math.max(...size.max.map((v, k) => v - size.min[k]!)) / 40000);
    const p = new Vector3();
    const grow = (solid: Solid, triangle: number, from: BufferGeometry, shift: number): void => {
      solid.triangles.push(triangle + shift);
      const at = from.getAttribute('position');
      for (let k = 0; k < 3; k++) {
        p.fromBufferAttribute(at, from.index!.getX(triangle * 3 + k));
        solid.min.min(p);
        solid.max.max(p);
      }
    };
    const fresh = (of: number): Solid => ({ triangles: [], min: new Vector3(Infinity, Infinity, Infinity), max: new Vector3(-Infinity, -Infinity, -Infinity), matter: of, chapter: 0, order: 0, lands: 0 });
    const found = new Map<number, Solid>();
    // A panel is painted outside and black inside: the matter with the most triangles speaks for it.
    const votes = new Map<number, Uint32Array>();
    if (sheet) inSheets(model, ids, sheet);
    ids.forEach((id, i) => {
      let solid = found.get(id);
      if (!solid) {
        found.set(id, (solid = fresh(0)));
        votes.set(id, new Uint32Array(Object.keys(NAMES).length));
      }
      if (matter) votes.get(id)![Math.round(matter.getX(index.getX(i * 3)))]!++;
      grow(solid, i, model, 0);
    });
    for (const [id, solid] of found) {
      const count = votes.get(id)!;
      solid.matter = count.indexOf(Math.max(...count));
    }
    // The largest piece is the body: it says how wide the vehicle is without its mirrors.
    const body = [...found.values()].reduce((a, b) => (b.min.distanceToSquared(b.max) > a.min.distanceToSquared(a.max) ? b : a));
    const whole: Whole = { ...size, flank: Math.max(body.max.z, -body.min.z) };
    // What is above each place: the highest sheet or pane over a grid of the floor.
    const [nx, nz] = [64, 28];
    const roof = new Float32Array(nx * nz).fill(-Infinity);
    const cell = (v: number, k: 0 | 2, n: number): number => Math.min(n - 1, Math.max(0, Math.floor(((v - whole.min[k]) / (whole.max[k] - whole.min[k])) * n)));
    for (let i = 0; i < index.count; i += 3) {
      const of = NAMES[matter ? Math.round(matter.getX(index.getX(i))) : 0];
      if (of !== 'paint' && of !== 'livery' && of !== 'glass') continue;
      const [a, b, c] = [index.getX(i), index.getX(i + 1), index.getX(i + 2)];
      const [x0, x1] = [Math.min(place.getX(a), place.getX(b), place.getX(c)), Math.max(place.getX(a), place.getX(b), place.getX(c))];
      const [z0, z1] = [Math.min(place.getZ(a), place.getZ(b), place.getZ(c)), Math.max(place.getZ(a), place.getZ(b), place.getZ(c))];
      const y = Math.min(place.getY(a), place.getY(b), place.getY(c));
      for (let u = cell(x0, 0, nx); u <= cell(x1, 0, nx); u++) for (let w = cell(z0, 2, nz); w <= cell(z1, 2, nz); w++) roof[u * nz + w] = Math.max(roof[u * nz + w]!, y);
    }
    const solids: Solid[] = [];
    const together = new Map<string, Solid>();
    const turning = new Map<Solid, 'x' | 'z'>();
    for (const s of found.values()) {
      const over = roof[cell((s.min.x + s.max.x) / 2, 0, nx) * nz + cell((s.min.z + s.max.z) / 2, 2, nz)]!;
      const told = trade.place({ matter: NAMES[s.matter] ?? 'plain', min: s.min.toArray(), max: s.max.toArray(), covered: over > s.max.y + 0.03 }, whole);
      const one = told.with === null ? undefined : together.get(told.with);
      if (one) {
        for (const t of s.triangles) one.triangles.push(t);
        one.min.min(s.min);
        one.max.max(s.max);
        continue;
      }
      if (told.with !== null) together.set(told.with, s);
      s.chapter = told.chapter;
      s.order = told.order;
      if (told.runs) turning.set(s, told.runs);
      solids.push(s);
    }
    for (const s of solids) {
      const runs = turning.get(s);
      s.way = trade.way({ chapter: s.chapter, order: s.order, with: null }, { min: s.min.toArray(), max: s.max.toArray() }, whole);
      if (!runs) continue;
      s.way = { ...s.way, runs };
      s.hub = heartOf(model, s.triangles);
    }

    const step = file.getAttribute(STEP_ATTRIBUTE);
    const parts = new Map<number, Solid>();
    const shift = index.count / 3;
    const own = file.getAttribute(MATTER_ATTRIBUTE);
    for (let i = 0; i < file.index!.count / 3; i++) {
      const v = file.index!.getX(i * 3);
      const code = Math.round(step.getX(v));
      let solid = parts.get(code);
      if (!solid) {
        const told = stepOf(code);
        parts.set(code, (solid = fresh(Math.round(own.getX(v)))));
        Object.assign(solid, told);
        solids.push(solid);
      }
      grow(solid, i, file, shift);
    }
    if (sheet) {
      // Metres of a car: a frame of a ship comes from as far as its own size asks.
      const far = Math.max(1, 0.6 * this.scale);
      for (const s of parts.values()) {
        if (s.way!.runs) s.hub = heartOf(file, s.triangles.map((t) => t - shift));
        s.way = { ...s.way!, from: s.way!.from.map((v) => v * far) as [number, number, number] };
      }
    }
    const heart = solids.filter((s) => trade.near.includes(s.chapter) && s.way?.until === null).reduce((sum, s, _, all) => sum.addScaledVector(p.addVectors(s.min, s.max), 0.5 / all.length), new Vector3());
    for (const s of solids) {
      s.apart = trade.apart(s.chapter, p.addVectors(s.min, s.max).multiplyScalar(0.5).toArray(), whole, heart.toArray());
      if (s.way!.until && (s.min.z + s.max.z) / 2 < 0) s.way = { ...s.way!, from: [s.way!.from[0], s.way!.from[1], -s.way!.from[2]] };
    }
    return { geometry: joined(model, file), solids: solids.sort((a, b) => a.chapter - b.chapter || a.order - b.order) };
  }

  private takeApart(geometry: BufferGeometry, kind: AssemblyKind, floor: number, size: Vector3, wide: number): Solid[] {
    const place = geometry.getAttribute('position');
    const matter = geometry.getAttribute(MATTER_ATTRIBUTE);
    const index = geometry.index!;
    const ids = solidsOf(geometry, Math.max(size.x, size.y, size.z) / 40000);
    const count = new Map<number, number>();
    for (const id of ids) count.set(id, (count.get(id) ?? 0) + 1);
    const found = new Map<string, Solid>();
    const p = new Vector3();
    const c = new Vector3();
    const plate = PLATE * Math.max(size.y, 0.6 * wide);
    ids.forEach((id, i) => {
      const of = matter ? Math.round(matter.getX(index.getX(i * 3))) : 0;
      let name = `${id}`;
      if (count.get(id)! > LARGE_TRIANGLES) {
        c.set(0, 0, 0);
        for (let k = 0; k < 3; k++) c.add(p.fromBufferAttribute(place, index.getX(i * 3 + k)));
        c.divideScalar(3 * plate);
        // A long triangle cut from its neighbours is a splinter: those stay together.
        const [a, b, d] = [0, 1, 2].map((k) => index.getX(i * 3 + k)) as [number, number, number];
        const long = Math.max(gap(place, a, b), gap(place, b, d), gap(place, d, a));
        name = long > 0.6 * plate ? `${id}/${of}` : `${id}/${of}/${Math.floor(c.x)}/${Math.floor(c.y)}/${Math.floor(c.z)}`;
      }
      let solid = found.get(name);
      if (!solid) found.set(name, (solid = { triangles: [], min: new Vector3(Infinity, Infinity, Infinity), max: new Vector3(-Infinity, -Infinity, -Infinity), matter: of, chapter: 0, order: 0, lands: 0 }));
      solid.triangles.push(i);
      for (let k = 0; k < 3; k++) {
        p.fromBufferAttribute(place, index.getX(i * 3 + k));
        solid.min.min(p);
        solid.max.max(p);
      }
    });
    const solids = [...found.values()];
    for (const s of solids) {
      const [bottom, top] = [(s.min.y - floor) / size.y, (s.max.y - floor) / size.y];
      s.chapter = chapterOf(kind, NAMES[s.matter] ?? 'plain', bottom, top, Math.hypot(s.max.x - s.min.x, s.max.z - s.min.z) / wide);
      // From the ground up, and round the thing at each height; a car from its nose to its tail.
      const [x, z] = [(s.min.x + s.max.x) / 2 - this.foot.x, (s.min.z + s.max.z) / 2 - this.foot.z];
      s.order = kind === 'building' ? Math.floor(bottom * 14) + (Math.atan2(z, x) / Math.PI + 1) / 2.01 : -x / size.x + 0.25 * bottom;
    }
    return solids.sort((a, b) => a.chapter - b.chapter || a.order - b.order);
  }

  /** The points dealt again so that no two solids share one, each with the middle of its solid. */
  private dealt(geometry: BufferGeometry): BufferGeometry {
    const old: number[] = [];
    const list: number[] = [];
    const pivots: number[] = [];
    const ways: number[] = [];
    const aparts: number[] = [];
    const index = geometry.index!;
    for (const solid of this.solids) {
      const known = new Map<number, number>();
      const c = pivotOf(solid);
      for (const triangle of solid.triangles)
        for (let k = 0; k < 3; k++) {
          const v = index.getX(triangle * 3 + k);
          let mine = known.get(v);
          if (mine === undefined) {
            mine = old.length;
            old.push(v);
            pivots.push(c.x, c.y, c.z);
            if (solid.way) ways.push(...solid.way.from, solid.way.spin);
            if (solid.apart) aparts.push(...solid.apart);
            known.set(v, mine);
          }
          list.push(mine);
        }
    }
    const made = new BufferGeometry();
    for (const [name, a] of Object.entries(geometry.attributes)) {
      const data = new (a.array.constructor as new (n: number) => Float32Array)(old.length * a.itemSize);
      const from = a as BufferAttribute;
      const stride = (from as unknown as { data?: { stride: number } }).data?.stride ?? a.itemSize;
      const first = (from as unknown as { offset?: number }).offset ?? 0;
      old.forEach((v, i) => {
        for (let k = 0; k < a.itemSize; k++) data[i * a.itemSize + k] = a.array[v * stride + first + k]!;
      });
      made.setAttribute(name, new BufferAttribute(data, a.itemSize, a.normalized));
    }
    made.setAttribute('aPivot', new BufferAttribute(new Float32Array(pivots), 3));
    made.setAttribute('aLands', new BufferAttribute(new Float32Array(old.length), 1));
    if (this.gear) {
      made.setAttribute('aWay', new BufferAttribute(new Float32Array(ways), 4));
      made.setAttribute('aApart', new BufferAttribute(new Float32Array(aparts), 3));
      made.setAttribute('aRuns', new BufferAttribute(new Float32Array(old.length * 4), 4));
    }
    made.setIndex(list);
    return made;
  }

  private flown<M extends Material>(material: M, normals = true): M {
    const { onBeforeCompile: hook, customProgramCacheKey: key } = material;
    const told = { uAt: this.at, uOpen: this.open, uMiddle: { value: this.foot }, uSpan: { value: 1 / this.unit } };
    material.onBeforeCompile = (shader, renderer) => {
      hook.call(material, shader, renderer);
      Object.assign(shader.uniforms, told);
      shader.vertexShader = shader.vertexShader.replace('#include <common>', `#include <common>\n${this.gear ? '#define CUT_KNOWN\n' : ''}${MOVE}`);
      if (normals) shader.vertexShader = shader.vertexShader.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n  cutFlight();\n  objectNormal = cutTurned * objectNormal;');
      shader.vertexShader = shader.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>\n${normals ? '' : '  cutFlight();\n'}  transformed = cutPlace(transformed);`);
    };
    material.customProgramCacheKey = () => `cut-${normals}-${this.gear !== null} ${key.call(material)}`;
    this.materials.push(material);
    return material;
  }

  private dress(): void {
    const { geometry } = this;
    const rooms = geometry.hasAttribute(ROOM_ATTRIBUTE);
    const lit = new MeshStandardMaterial({ vertexColors: true, side: rooms ? DoubleSide : FrontSide });
    lit.name = 'cut';
    addMatter(lit, { metres: 1, rooms, time: this.at });
    if (this.paint) {
      const { onBeforeCompile: hook, customProgramCacheKey: key } = lit;
      const { paint } = this;
      lit.onBeforeCompile = (shader, renderer) => {
        hook.call(lit, shader, renderer);
        shader.uniforms.uPaint = { value: paint };
        shader.fragmentShader = `uniform vec3 uPaint;\n${shader.fragmentShader}`.replace('#include <color_fragment>', `#include <color_fragment>\n  if (mwIs(${MATTER.livery}.0)) diffuseColor.rgb *= uPaint;`);
      };
      lit.customProgramCacheKey = () => `painted ${key.call(lit)}`;
    }
    const put = (part: BufferGeometry, material: Material, glass: boolean): void => {
      const mesh = new Mesh(part, material);
      mesh.position.copy(this.foot).negate();
      mesh.castShadow = mesh.receiveShadow = !glass;
      mesh.renderOrder = glass ? 1 : 0;
      mesh.frustumCulled = false;
      if (!glass) mesh.customDepthMaterial = this.flown(rooms ? leafShadowMaterial() : new MeshDepthMaterial({ depthPacking: RGBADepthPacking }), false);
      this.group.add(mesh);
      this.parts.push(part);
    };
    const [body, panes] = splitGlass(geometry);
    put(body, this.flown(lit), false);
    if (panes) put(panes, this.flown(glassMaterial()), true);
  }

  learn(plan: MakingPlan, openings: readonly Opening[], air: IUniform<number>): void {
    this.openings = openings;
    this.spans = plan.stages;
    this.madeAt = plan.madeAt;
    this.marks.length = 0;
    const all: Mark[] = [];
    plan.stages.forEach((stage, i) => {
      const mine = this.solids.filter((s) => s.chapter === i);
      // The seats and the panels take their time, one after the other; then all that is small rains on them.
      const large = this.trade?.slow.includes(i) ? mine.filter((s) => isLarge(s, this.scale)).length : 0;
      const turn = large > 0 && large < mine.length ? stage.start + LARGE_SHARE * (stage.end - stage.start) : 0;
      const times = turn
        ? [...strokes({ ...stage, end: turn, events: stage.events.filter((e) => e < turn) }, large), ...strokes({ ...stage, start: turn, events: stage.events.filter((e) => e >= turn) }, mine.length - large, 0.6)]
        : strokes(stage, mine.length, 0.6);
      times.forEach((t, k) => {
        const s = mine[k]!;
        s.lands = Math.max(t, 0.9);
        all.push({ t: s.lands, p: s.min.clone().add(s.max).multiplyScalar(0.5).sub(this.foot).multiplyScalar(this.unit) });
      });
    });
    all.sort((a, b) => a.t - b.t);
    const each = Math.max(1, Math.floor(all.length / BURSTS));
    this.marks.push(...all.filter((_, i) => i % each === 0));
    // The time of a solid, found again from its middle.
    const times = new Map(this.solids.map((s) => [this.name(...pivotOf(s).toArray()), s]));
    const { leaves, starts } = this.trade ?? NONE;
    const end = (chapter: number): number => plan.stages[chapter]?.end ?? Infinity;
    const until = { wheels: end(leaves.wheels) - 0.3, frame: end(leaves.frame) - 0.3 };
    for (const part of this.parts) {
      const pivot = part.getAttribute('aPivot');
      const lands = part.getAttribute('aLands') as BufferAttribute;
      const runs = part.getAttribute('aRuns') as BufferAttribute | undefined;
      for (let i = 0; i < pivot.count; i++) {
        const s = times.get(this.name(pivot.getX(i), pivot.getY(i), pivot.getZ(i)));
        lands.setX(i, s?.lands ?? plan.madeAt - 1);
        const { until: stays = null, runs: axis = null } = s?.way ?? {};
        // The engine is tried as soon as it has its box; what it drives further on, once the axles are there.
        const from = Math.min(1e6, end(s && s.chapter < starts.with ? starts.alone : starts.driven));
        runs?.setXYZW(i, stays ? until[stays] : 1e6, from, axis === 'x' || axis === 'y' ? RUNS : 0, axis === 'z' || axis === 'y' ? RUNS : 0);
      }
      lands.needsUpdate = true;
      if (runs) runs.needsUpdate = true;
    }
    this.sparks?.dispose();
    this.sparks = sparksAt(this.marks, 9, air);
    this.sparks.mesh.scale.setScalar(1 / this.unit);
    this.group.add(this.sparks.mesh);
  }

  glare(t: number): number {
    if (!this.trade || !this.spans) return this.bears;
    const from = this.spans[this.trade.skin]!.start - 1;
    const k = Math.min(1, Math.max(0, (t - from) / 1.5));
    return 1 + (this.bears - 1) * k * k * (3 - 2 * k);
  }

  /** The box of what is being worked on at `t`, for the camera: an engine from near, the frame it goes in from further; `null`: always all of it. */
  focus(t: number): { middle: Vector3; reach: number } | null {
    if (!this.trade || !this.spans) return null;
    const { spans, trade } = this;
    const [heart, bare, all] = this.boxes();
    // How near the eye is: it goes from one chapter to the next in the first seconds of that one.
    let near = trade.near.includes(0) ? 1 : 0;
    spans.forEach((span, i) => {
      const wanted = trade.near.includes(i) ? 1 : 0;
      const k = Math.min(1, Math.max(0, (t - span.start) / Math.min(3, 0.6 * (span.end - span.start))));
      if (i > 0) near += (wanted - near) * k * k * (3 - 2 * k);
    });
    // A mast or a rotor comes late: until then nobody looks up there.
    const wide = trade.tall === undefined ? 0 : Math.min(1, Math.max(0, (t - spans[trade.tall]!.start) / 4));
    const full = new Box3(bare.min.clone().lerp(all.min, wide), bare.max.clone().lerp(all.max, wide));
    const [small, large] = [heart, full].map((box) => 0.5 * this.unit * box.getSize(new Vector3()).length()) as [number, number];
    const middle = heart.getCenter(new Vector3()).lerp(full.getCenter(new Vector3()), 1 - near).sub(this.foot).multiplyScalar(this.unit);
    // A long low frame needs less air above it than an engine on its stand, or than the body.
    const up = Math.min(1, Math.max(0, (t - spans[trade.skin]!.start) / 3));
    return { middle, reach: small + ((trade.air + (1.05 - trade.air) * up) * large - small) * (1 - near) };
  }

  round(share: number): number | null {
    return this.trade?.round(share) ?? null;
  }

  private boxes(): [Box3, Box3, Box3] {
    const made = [new Box3(), new Box3(), new Box3()] as [Box3, Box3, Box3];
    const { near, bare } = this.trade!;
    for (const s of this.solids) {
      if (s.way?.until) continue;
      if (near.includes(s.chapter)) made[0].expandByPoint(s.min).expandByPoint(s.max);
      made[2].expandByPoint(s.min).expandByPoint(s.max);
      if (s.chapter <= bare) made[1].expandByPoint(s.min).expandByPoint(s.max);
    }
    this.boxes = () => made;
    return made;
  }

  private name(x: number, y: number, z: number): string {
    return `${Math.fround(x)},${Math.fround(y)},${Math.fround(z)}`;
  }

  update(t: number): void {
    this.at.value = t;
    this.open.value = openAt(this.openings, t);
    this.whole = t > this.madeAt && this.open.value === 0;
  }

  dispose(): void {
    this.group.removeFromParent();
    this.sparks?.dispose();
    this.geometry.dispose();
    for (const part of this.parts) part.dispose();
    for (const material of this.materials) material.dispose();
  }
}
