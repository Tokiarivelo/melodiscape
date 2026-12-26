/**
 * Any model of the worlds (a villa, a car, a lighthouse) taken to pieces and built again by a song. A model is one mesh; its solids are found again by
 * the points they share, each gets the chapter of its trade (`engine/making/assembly.ts`) and a landing time, and the graphics card flies them.
 */
import { BufferAttribute, BufferGeometry, DoubleSide, FrontSide, Group, Mesh, MeshDepthMaterial, MeshStandardMaterial, RGBADepthPacking, Vector3, type Color, type IUniform, type Material } from 'three';
import { ASSEMBLY_CHAPTERS, chapterOf, FLIGHT_S, openAt, type AssemblyKind, type Opening } from '../../engine/making/assembly';
import { strokes } from '../../engine/making/calendar';
import type { MakingPlan } from '../../engine/making/plan';
import type { ForgeStageSpec } from '../../engine/forge/types';
import { lodGeometries } from '../shapes/lod-twins';
import { addMatter, glassMaterial, leafShadowMaterial, LOD_ATTRIBUTE, MATTER, MATTER_ATTRIBUTE, ROOM_ATTRIBUTE, splitGlass } from '../shapes/matter-shading';
import { sparksAt, type Assembly, type Mark } from './assembly';
import type { Sprays } from './sprays';

/** A solid with more triangles than this, or wider than this share of the whole, comes in several plates. */
const LARGE_TRIANGLES = 900;
const PLATE = 0.17;
/** Of a wide thing, this much of its diagonal is one unit of the stage. */
const WIDE = 0.68;
/** Bursts of sparks for the whole making. */
const BURSTS = 170;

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

const gap = (p: { getX(i: number): number; getY(i: number): number; getZ(i: number): number }, a: number, b: number): number => Math.hypot(p.getX(a) - p.getX(b), p.getY(a) - p.getY(b), p.getZ(a) - p.getZ(b));

interface Solid {
  triangles: number[];
  min: Vector3;
  max: Vector3;
  matter: number;
  chapter: number;
  order: number;
  lands: number;
}

const MOVE = /* glsl */ `
uniform float uAt; uniform float uOpen; uniform vec3 uMiddle; uniform float uSpan;
attribute float aLands; attribute vec3 aPivot;
mat3 cutTurned = mat3(1.0); vec3 cutAway = vec3(0.0); float cutShown = 1.0;
void cutFlight() {
  float k = (uAt - aLands) / ${FLIGHT_S.toFixed(2)} + 1.0;
  float c = clamp(k, 0.0, 1.0);
  float away = 0.82 * pow(1.0 - c, 2.6) + 0.18 * (1.0 - c);
  cutShown = step(0.0, k) * min(1.0, k / 0.22);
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
  float s = sin(a), co = cos(a), q = 1.0 - co;
  cutTurned = mat3(co + u.x * u.x * q, u.y * u.x * q + u.z * s, u.z * u.x * q - u.y * s,
                   u.x * u.y * q - u.z * s, co + u.y * u.y * q, u.z * u.y * q + u.x * s,
                   u.x * u.z * q + u.y * s, u.y * u.z * q - u.x * s, co + u.z * u.z * q);
}
vec3 cutPlace(vec3 p) { return cutShown <= 0.0 ? vec3(0.0, -1e4, 0.0) : aPivot + cutTurned * (p - aPivot) * cutShown + cutAway; }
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
  private readonly materials: Material[] = [];
  private readonly parts: BufferGeometry[] = [];
  private readonly at: IUniform<number> = { value: 0 };
  private readonly open: IUniform<number> = { value: 0 };
  private readonly foot: Vector3;
  private openings: readonly Opening[] = [];
  private madeAt = Infinity;
  private sparks: Sprays | null = null;

  /** `file`: a model of `apps/web/public/models` that carries its matters; `paint`: the colour of what an instance paints there (the body of a car). */
  constructor(
    file: BufferGeometry,
    kind: AssemblyKind,
    private readonly paint: Color | null = null,
  ) {
    const full = file.hasAttribute(LOD_ATTRIBUTE) ? lodGeometries(file)[0] : file;
    full.computeBoundingBox();
    const box = full.boundingBox!;
    const size = box.getSize(new Vector3());
    const wide = Math.hypot(size.x, size.z);
    this.unit = 1 / Math.max(size.y, WIDE * wide);
    this.size = size.clone().multiplyScalar(this.unit);
    this.foot = new Vector3((box.min.x + box.max.x) / 2, box.min.y, (box.min.z + box.max.z) / 2);
    this.chapters = ASSEMBLY_CHAPTERS[kind];
    this.solids = this.takeApart(full, kind, box.min.y, size, wide);
    this.geometry = this.dealt(full);
    this.group.scale.setScalar(this.unit);
    this.dress();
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
    const index = geometry.index!;
    for (const solid of this.solids) {
      const known = new Map<number, number>();
      const c = solid.min.clone().add(solid.max).multiplyScalar(0.5);
      for (const triangle of solid.triangles)
        for (let k = 0; k < 3; k++) {
          const v = index.getX(triangle * 3 + k);
          let mine = known.get(v);
          if (mine === undefined) {
            mine = old.length;
            old.push(v);
            pivots.push(c.x, c.y, c.z);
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
    made.setIndex(list);
    return made;
  }

  private flown<M extends Material>(material: M, normals = true): M {
    const { onBeforeCompile: hook, customProgramCacheKey: key } = material;
    const told = { uAt: this.at, uOpen: this.open, uMiddle: { value: this.foot }, uSpan: { value: 1 / this.unit } };
    material.onBeforeCompile = (shader, renderer) => {
      hook.call(material, shader, renderer);
      Object.assign(shader.uniforms, told);
      shader.vertexShader = shader.vertexShader.replace('#include <common>', `#include <common>\n${MOVE}`);
      if (normals) shader.vertexShader = shader.vertexShader.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n  cutFlight();\n  objectNormal = cutTurned * objectNormal;');
      shader.vertexShader = shader.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>\n${normals ? '' : '  cutFlight();\n'}  transformed = cutPlace(transformed);`);
    };
    material.customProgramCacheKey = () => `cut-${normals} ${key.call(material)}`;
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
    this.madeAt = plan.madeAt;
    this.marks.length = 0;
    const all: Mark[] = [];
    plan.stages.forEach((stage, i) => {
      const mine = this.solids.filter((s) => s.chapter === i);
      strokes(stage, mine.length, 0.6).forEach((t, k) => {
        const s = mine[k]!;
        s.lands = Math.max(t, 0.9);
        all.push({ t: s.lands, p: s.min.clone().add(s.max).multiplyScalar(0.5).sub(this.foot).multiplyScalar(this.unit) });
      });
    });
    all.sort((a, b) => a.t - b.t);
    const each = Math.max(1, Math.floor(all.length / BURSTS));
    this.marks.push(...all.filter((_, i) => i % each === 0));
    // The time of a solid, found again from its middle.
    const times = new Map(this.solids.map((s) => [this.name(...s.min.clone().add(s.max).multiplyScalar(0.5).toArray()), s.lands]));
    for (const part of this.parts) {
      const pivot = part.getAttribute('aPivot');
      const lands = part.getAttribute('aLands') as BufferAttribute;
      for (let i = 0; i < pivot.count; i++) lands.setX(i, times.get(this.name(pivot.getX(i), pivot.getY(i), pivot.getZ(i))) ?? plan.madeAt - 1);
      lands.needsUpdate = true;
    }
    this.sparks?.dispose();
    this.sparks = sparksAt(this.marks, 9, air);
    this.sparks.mesh.scale.setScalar(1 / this.unit);
    this.group.add(this.sparks.mesh);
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
