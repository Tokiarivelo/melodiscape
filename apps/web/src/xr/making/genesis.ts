/**
 * A chibi made in front of us, from an empty wire to its varnish, as a pure function of the time of the song: twisted wire along its bones, balls of clay that
 * fly in and are pressed on, a tool that goes round and cuts the shape, small pieces set one by one, jets and ribbons of paint that hit it and run, a line of
 * varnish. The chapters, strokes and beats come from `engine/making`; the figure is the file's own, its matter lent for the time of the making.
 */
import {
  BufferAttribute,
  BufferGeometry,
  CatmullRomCurve3,
  Color,
  CylinderGeometry,
  Float32BufferAttribute,
  Group,
  Matrix3,
  Matrix4,
  Mesh,
  MeshStandardMaterial,
  SphereGeometry,
  TorusGeometry,
  Vector2,
  Vector3,
  type Bone,
  type IUniform,
  type Material,
  type Object3D,
} from 'three';
import { CLAY_WAIT, PAINT_ORDER, PAINT_SPEED, paintWay, partKind, spiralAt, strokes, strokeTime, type PartKind } from '../../engine/making/calendar';
import type { MakingPlan } from '../../engine/making/plan';
import type { ForgeStageSpan } from '../../engine/forge/types';
import { wireGeometry, wiresOf } from './armature';
import { makingDepth, makingMatter, type MatterUniforms } from './matter';
import { metal } from './metals';
import { apart, restOf, scatter, type Sample } from './rest';
import { aimed, Sprays, type Fleck } from './sprays';

/** Balls of clay, hits of paint, seconds a ball and a jet fly, seconds of the ribbons. */
const BALLS = 430;
const HITS = 84;
const BALL_S = 0.75;
const JET_S = 0.2;
const RIBBONS = 9;
const RIBBON_S = 2.4;
const CLAY = new Color(0.42, 0.175, 0.095);
const GOLD = new Color(5.2, 2.9, 0.9);
const WELD = new Color(7, 4.4, 2.2);
/** How long the sparks of the end stay after the figure is made. */
export const AFTERGLOW_S = 1.8;

/** Numbers from 0 to 1, always the same ones. */
function dice(seed: number): () => number {
  let s = seed;
  return () => {
    s = (s * 48271) % 2147483647;
    return s / 2147483647;
  };
}

interface Part {
  mesh: Mesh;
  kind: PartKind;
  rest: Matrix4;
  middle: Vector3;
  size: number;
  /** For a piece set whole: when. */
  set: number;
}

interface Hit {
  p: Vector3;
  n: Vector3;
  t: number;
  colour: Color;
  kind: PartKind;
}

interface Mark {
  t: number;
  p: Vector3;
}

/** Seeds in boxes: the nearest one without asking them all. */
class Boxes {
  private readonly boxes = new Map<string, number[]>();
  constructor(
    private readonly points: readonly Vector3[],
    private readonly side: number,
  ) {
    points.forEach((p, i) => {
      const k = this.key(Math.floor(p.x / side), Math.floor(p.y / side), Math.floor(p.z / side));
      const box = this.boxes.get(k);
      if (box) box.push(i);
      else this.boxes.set(k, [i]);
    });
  }
  private key(x: number, y: number, z: number): string {
    return `${x},${y},${z}`;
  }
  nearest(p: Vector3): number {
    const [x, y, z] = [Math.floor(p.x / this.side), Math.floor(p.y / this.side), Math.floor(p.z / this.side)];
    let best = -1;
    let gap = Infinity;
    for (let r = 0; r < 24; r++) {
      for (let i = -r; i <= r; i++)
        for (let j = -r; j <= r; j++)
          for (let k = -r; k <= r; k++) {
            if (Math.max(Math.abs(i), Math.abs(j), Math.abs(k)) !== r) continue;
            for (const n of this.boxes.get(this.key(x + i, y + j, z + k)) ?? []) {
              const d = p.distanceToSquared(this.points[n]!);
              if (d < gap) {
                gap = d;
                best = n;
              }
            }
          }
      if (best >= 0 && r * this.side > Math.sqrt(gap)) break;
    }
    return best;
  }
}

export interface GenesisOptions {
  /** The meshes of the figure, effects left out; the figure stands in the pose it was modelled in, its matrices up to date. */
  readonly meshes: readonly Mesh[];
  readonly holder: Object3D;
  readonly height: number;
  readonly plan: MakingPlan;
  /** The time of the song for the figure's matter. */
  readonly time: IUniform<number>;
  /** The same for what is in the air, which goes on after the figure is made. */
  readonly air: IUniform<number>;
}

export class ChibiGenesis {
  /** Everything that is not the figure, in heights of it; goes in the holder. */
  readonly group = new Group();
  private readonly uniforms: MatterUniforms;
  private readonly parts = new Map<Mesh, { own: Material | Material[]; lent: Material | Material[] }>();
  private readonly copies = new Map<Material, MeshStandardMaterial>();
  private readonly depth;
  private readonly sprays: Sprays[] = [];
  private readonly wire: Mesh;
  private readonly ribbons: Mesh;
  private readonly loop = new Group();
  private readonly needle = new Group();
  private readonly metals: Material[] = [];
  private readonly work: Mark[] = [];
  private readonly tool: Mark[] = [];
  private readonly toolWay: Vector3[] = [];
  private readonly pieces: Mark[] = [];
  private readonly stage: Record<'armature' | 'clay' | 'shape' | 'detail' | 'paint' | 'varnish', ForgeStageSpan>;
  private readonly at = new Vector3();

  constructor({ meshes, holder, height, plan, time, air }: GenesisOptions) {
    const span = (id: string): ForgeStageSpan => plan.stages.find((s) => s.id === id)!;
    this.stage = { armature: span('armature'), clay: span('clay'), shape: span('shape'), detail: span('detail'), paint: span('paint'), varnish: span('varnish') };
    const { armature, clay, shape, detail, paint, varnish } = this.stage;
    this.uniforms = { uMaking: time, uVarnish: { value: new Vector2(varnish.start + 0.1, Math.max(0.4, (varnish.end - varnish.start) * 0.62)) } };
    this.depth = makingDepth(this.uniforms);
    const random = dice(20261226);
    this.group.scale.setScalar(height);
    const balls: Fleck[] = [];
    const flecks: Fleck[] = [];
    const sparks: Fleck[] = [];
    const spray = (): Vector3 => new Vector3(random() - 0.5, random() - 0.5, random() - 0.5).normalize();

    // 1. The parts.
    holder.updateMatrixWorld(true);
    const parts = meshes.map((mesh): Part => {
      const rest = restOf(mesh, holder, height);
      mesh.geometry.computeBoundingBox();
      const box = mesh.geometry.boundingBox!.clone().applyMatrix4(rest);
      return { mesh, kind: partKind(mesh.name || mesh.parent?.name || ''), rest, middle: box.getCenter(new Vector3()), size: box.getSize(new Vector3()).length(), set: 0 };
    });
    const whole = (part: Part): boolean => part.kind === 'detail' || part.kind === 'eye';
    const floor = Math.max(0, ...parts.filter((p) => p.kind === 'plinth').map((p) => p.middle.y * 2));

    // 2. Small pieces, from the feet up, the eyes last.
    const small = parts.filter(whole).sort((a, b) => Number(a.kind === 'eye') - Number(b.kind === 'eye') || a.middle.y - b.middle.y);
    strokes(detail, small.length, 0.5).forEach((t, i) => (small[i]!.set = t));
    this.pieces = small.map(({ set, middle }) => ({ t: set, p: middle }));

    // 3. Clay: balls spread over the large parts, from the feet up.
    const large = parts.filter((p) => !whole(p) && p.kind !== 'plinth');
    const seeds = apart(scatter(large, 7000, random), BALLS);
    const wait = (s: Sample): number => s.p.y + CLAY_WAIT[large[s.mesh]!.kind] + 0.05 * random();
    const order = seeds.map((s) => ({ s, k: wait(s) })).sort((a, b) => a.k - b.k).map(({ s }) => s);
    const landed = strokes(clay, order.length, 0.4);
    const boxes = new Boxes(order.map((s) => s.p), 0.06);
    order.forEach(({ p, n }, i) => {
      const t = landed[i]!;
      const a = Math.atan2(n.z, n.x) + 1.1 + 0.5 * random();
      const from = new Vector3(Math.cos(a) * (0.95 + 0.4 * random()), p.y * 0.5 + 0.35 + 0.5 * random(), Math.sin(a) * (0.95 + 0.4 * random()));
      balls.push({ from, speed: aimed(from, p, BALL_S, new Vector3()), at: t - BALL_S, life: BALL_S, size: 0.019 + 0.012 * random(), colour: CLAY.clone().multiplyScalar(0.85 + 0.3 * random()), whole: true, soft: 0.1 });
      this.work.push({ t, p });
    });

    // 4. Paint: hits spread over the figure, each kind in its turn.
    const hits = this.throwPaint(parts, paint, random);
    for (const { p, n, t, colour } of hits) {
      this.work.push({ t, p });
      const a = Math.atan2(n.z, n.x) + 0.7 * (random() - 0.5);
      const nozzle = new Vector3(Math.cos(a) * 1.15, p.y + 0.35 * (random() - 0.3), Math.sin(a) * 1.15);
      for (let i = 0; i < 20; i++) {
        const from = nozzle.clone().addScaledVector(spray(), 0.035);
        const to = p.clone().addScaledVector(spray(), 0.012);
        flecks.push({ from, speed: aimed(from, to, JET_S, new Vector3()), at: t - JET_S + i * 0.011, life: JET_S, size: 0.006 + 0.008 * random(), colour, whole: true });
      }
      for (let i = 0; i < 26; i++) {
        const speed = n.clone().multiplyScalar(0.25 + 0.5 * random()).addScaledVector(spray(), 0.75).add(new Vector3(0, 0.45 * random(), 0));
        flecks.push({ from: p.clone().addScaledVector(n, 0.012), speed, at: t + 0.012 * random(), life: 0.7 + 1.5 * random(), size: 0.0035 + 0.0085 * random() ** 2, colour });
      }
    }

    // 5. The points of the figure.
    const { spiral } = this.give(parts, order, landed, boxes, hits, plan);
    this.walkTool(spiral, shape, plan);
    for (const cut of this.tool) {
      this.work.push(cut);
      for (let i = 0; i < 3; i++) {
        const out = cut.p.clone().setY(0).normalize();
        flecks.push({ from: cut.p.clone(), speed: out.multiplyScalar(0.35 + 0.5 * random()).addScaledVector(spray(), 0.4).add(new Vector3(0, 0.35, 0)), at: cut.t + 0.03 * i, life: 0.9 + 0.8 * random(), size: 0.004 + 0.006 * random(), colour: CLAY.clone().multiplyScalar(1.1 + 0.4 * random()), soft: 0.8 });
      }
    }
    for (const piece of this.pieces) {
      this.work.push(piece);
      for (let i = 0; i < 7; i++) sparks.push({ from: piece.p.clone(), speed: spray().multiplyScalar(0.45), at: piece.t + 0.05, life: 0.3 + 0.35 * random(), size: 0.0022, colour: WELD, weight: 0.4 });
    }

    // 6. The wire.
    const joints = new Map<string, Vector3>();
    const own = new Matrix4().copy(holder.matrixWorld).invert();
    holder.traverse((node) => {
      if ((node as Bone).isBone) joints.set(node.name, node.getWorldPosition(new Vector3()).applyMatrix4(own).divideScalar(height));
    });
    const face = parts.find((p) => /^skin_head/.test(p.mesh.name));
    const skull = face ? { middle: face.middle, half: face.mesh.geometry.boundingBox!.clone().applyMatrix4(face.rest).getSize(new Vector3()).multiplyScalar(0.5) } : null;
    const wires = wiresOf(joints, skull, floor);
    const strokesOfWire = Math.max(1, ...wires.map((w) => w.stroke + 1));
    const begins = strokes(armature, strokesOfWire, 0.9);
    const when = (stroke: number): { start: number; long: number } => ({ start: begins[stroke]!, long: 0.85 });
    this.wire = this.lit(wireGeometry(wires, when), this.wireMatter());
    for (const { through, stroke, closed } of wires) {
      const curve = new CatmullRomCurve3([...through], closed ?? false, 'centripetal');
      const { start, long } = when(stroke);
      for (const u of [0.2, 0.6, 1]) this.work.push({ t: start + u * long, p: curve.getPointAt(u) });
      for (let i = 0; i < 26; i++) {
        const u = random();
        sparks.push({ from: curve.getPointAt(u), speed: spray().multiplyScalar(0.3 + 0.5 * random()).add(new Vector3(0, 0.3, 0)), at: start + u * long, life: 0.25 + 0.5 * random(), size: 0.0018 + 0.0012 * random(), colour: WELD, weight: 0.9 });
      }
    }

    // 7. Ribbons of paint, the varnish and the last light.
    this.ribbons = this.lit(ribbonGeometry(ribbonsTo(hits, random)), this.ribbonMatter());
    const { x: from, y: long } = this.uniforms.uVarnish.value;
    for (let i = 0; i < 150; i++) {
      const y = random();
      const a = random() * Math.PI * 2;
      const r = 0.2 + 0.16 * random();
      sparks.push({ from: new Vector3(Math.cos(a) * r, y, Math.sin(a) * r), speed: new Vector3(-Math.sin(a) * 0.35, 0.25 + 0.3 * random(), Math.cos(a) * 0.35), at: from + long * y, life: 0.7 + 0.8 * random(), size: 0.0025, colour: GOLD, weight: -0.1 });
    }
    for (let k = 0; k <= 8; k++) this.work.push({ t: from + (long * k) / 8, p: new Vector3(0, k / 8, 0) });
    for (let i = 0; i < 320; i++) {
      const way = spray();
      way.y = Math.abs(way.y) * 0.8;
      sparks.push({ from: new Vector3(0, 0.45, 0).addScaledVector(way, 0.2), speed: way.multiplyScalar(1.1 + 1.7 * random()), at: plan.madeAt - 0.12 + 0.05 * random(), life: 0.8 + random(), size: 0.003 + 0.003 * random(), colour: GOLD, weight: 0.5 });
    }
    this.sprays.push(new Sprays(balls, air, { gloss: 0.6, round: 2 }), new Sprays(flecks, air), new Sprays(sparks, air, { lit: false, stretch: 5 }));
    for (const one of this.sprays) this.group.add(one.mesh);
    this.makeTools();
    this.work.sort((a, b) => a.t - b.t);
  }

  private lit(geometry: BufferGeometry, material: Material): Mesh {
    const mesh = new Mesh(geometry, material);
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    this.group.add(mesh);
    return mesh;
  }

  private throwPaint(parts: readonly Part[], stage: ForgeStageSpan, random: () => number): Hit[] {
    const groups = PAINT_ORDER.map((kind) => ({ kind, of: parts.filter((p) => p.kind === kind) })).filter((g) => g.of.length > 0);
    const shares: Readonly<Record<string, number>> = { body: 0.44, prop: 0.12, skin: 0.14, hair: 0.14, detail: 0.1, eye: 0.06 };
    const chosen = groups.flatMap(({ kind, of }) => {
      const n = Math.max(3, Math.round(HITS * (shares[kind] ?? 0.1)));
      const seeds = apart(scatter(of, 900, random), n);
      return seeds.sort((a, b) => b.p.y - a.p.y).map((s) => ({ kind, s, mesh: of[s.mesh]!.mesh }));
    });
    const times = strokes(stage, chosen.length, 1.1);
    return chosen.map(({ kind, s, mesh }, i) => {
      const colour = new Color(1, 1, 1);
      const painted = mesh.geometry.attributes.color;
      if (painted) colour.setRGB(painted.getX(s.vertex), painted.getY(s.vertex), painted.getZ(s.vertex));
      colour.multiply((mesh.material as MeshStandardMaterial).color);
      return { p: s.p, n: s.n, t: times[i]!, colour, kind };
    });
  }

  /** Gives every point its times and every matter its copy. Answers when the tool cuts where. */
  private give(parts: readonly Part[], seeds: readonly Sample[], landed: readonly number[], boxes: Boxes, hits: readonly Hit[], plan: MakingPlan): { spiral: { share: number; p: Vector3 }[] } {
    const { shape, detail, paint } = this.stage;
    const spiral: { share: number; p: Vector3 }[] = [];
    const p = new Vector3();
    const v = new Vector3();
    const spread = new Float32Array(seeds.length);
    const spots: { nearest: Int32Array; far: Float32Array }[] = [];
    // How wide each lump is: as far as its furthest point.
    for (const part of parts) {
      const place = part.mesh.geometry.attributes.position!;
      const nearest = new Int32Array(place.count);
      const far = new Float32Array(place.count);
      if (part.kind !== 'plinth' && part.kind !== 'detail' && part.kind !== 'eye') {
        for (let i = 0; i < place.count; i++) {
          p.fromBufferAttribute(place, i).applyMatrix4(part.rest);
          const n = (nearest[i] = boxes.nearest(p));
          far[i] = p.distanceTo(seeds[n]!.p);
          spread[n] = Math.max(spread[n]!, far[i]!);
        }
      }
      spots.push({ nearest, far });
    }
    parts.forEach((part, m) => {
      const { mesh, rest, kind, middle, set } = part;
      const place = mesh.geometry.attributes.position!;
      const when = new Float32Array(place.count * 4);
      const lump = new Float32Array(place.count * 4);
      const at = new Float32Array(place.count * 3);
      const back = new Matrix3().setFromMatrix4(rest).invert();
      const mine = hits.filter((h) => h.kind === kind);
      const { nearest, far } = spots[m]!;
      for (let i = 0; i < place.count; i++) {
        p.fromBufferAttribute(place, i).applyMatrix4(rest);
        at.set([p.x, p.y, p.z], i * 3);
        if (kind === 'plinth') {
          lump[i * 4 + 3] = 0;
          continue;
        }
        let painted = Infinity;
        for (const hit of mine) painted = Math.min(painted, hit.t + paintWay(p.x - hit.p.x, p.y - hit.p.y, p.z - hit.p.z) / PAINT_SPEED);
        painted = Math.min(painted, paint.end - 0.25);
        if (kind === 'detail' || kind === 'eye') {
          when.set([set, set, set, painted], i * 4);
          v.subVectors(middle, p).applyMatrix3(back);
          lump.set([v.x, v.y, v.z, -1], i * 4);
          continue;
        }
        const n = nearest[i]!;
        const seed = seeds[n]!;
        const share = spiralAt(p.x, p.y, p.z);
        if (i % 23 === 0) spiral.push({ share, p: p.clone() });
        // From the top to the bottom, the teeth of the rake go.
        const smoothed = detail.start + (1 - Math.min(1, p.y)) * 0.55 * (detail.end - detail.start);
        when.set([landed[n]!, strokeTime(plan, shape, share), smoothed, painted], i * 4);
        // Swells away from a point inside the lump: two points in one place go the same way.
        const wide = Math.max(1e-3, spread[n]!);
        v.copy(p).sub(seed.p).addScaledVector(seed.n, wide).normalize().multiplyScalar(0.016).applyMatrix3(back);
        lump.set([v.x, v.y, v.z, far[i]! / wide], i * 4);
      }
      mesh.geometry.setAttribute('aWhen', new BufferAttribute(when, 4));
      mesh.geometry.setAttribute('aLump', new BufferAttribute(lump, 4));
      mesh.geometry.setAttribute('aRest', new BufferAttribute(at, 3));
      const own = mesh.material as MeshStandardMaterial;
      let lent = own;
      if (own.isMeshStandardMaterial) {
        lent = this.copies.get(own) ?? makingMatter(own, this.uniforms);
        this.copies.set(own, lent);
      }
      this.parts.set(mesh, { own, lent });
    });
    return { spiral };
  }

  /** Where the tool is as it goes up round the figure: the furthest points out, on its way. */
  private walkTool(spiral: readonly { share: number; p: Vector3 }[], stage: ForgeStageSpan, plan: MakingPlan): void {
    const N = 150;
    const bins: Vector3[] = [];
    const out = (q: Vector3): number => Math.hypot(q.x, q.z);
    for (const { share, p } of spiral) {
      const k = Math.min(N - 1, Math.floor(share * N));
      if (!bins[k] || out(p) > out(bins[k]!)) bins[k] = p;
    }
    for (let k = 0; k < N; k++) {
      const p = bins[k];
      if (!p) continue;
      this.tool.push({ t: strokeTime(plan, stage, (k + 0.5) / N), p });
      this.toolWay.push(new Vector3(p.x, 0, p.z).normalize());
    }
  }

  private wireMatter(): Material {
    const material = new MeshStandardMaterial({ color: new Color(0.7, 0.7, 0.72), metalness: 1, roughness: 0.28 });
    material.name = 'armature';
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, { uMaking: this.uniforms.uMaking });
      shader.vertexShader = `attribute float aAlong;\nvarying float vAlong;\n${shader.vertexShader}`.replace('#include <begin_vertex>', '#include <begin_vertex>\n  vAlong = aAlong;');
      shader.fragmentShader = `uniform float uMaking;\nvarying float vAlong;\n${shader.fragmentShader}`
        .replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n  if (vAlong > uMaking) discard;')
        // The end that comes is hot.
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n  totalEmissiveRadiance += vec3(9.0, 3.2, 0.7) * exp(-9.0 * (uMaking - vAlong)) + vec3(1.6, 0.25, 0.02) * exp(-2.6 * (uMaking - vAlong));');
    };
    material.customProgramCacheKey = () => 'making-wire';
    return material;
  }

  private ribbonMatter(): Material {
    const material = new MeshStandardMaterial({ vertexColors: true, roughness: 0.06 });
    material.name = 'ribbon';
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, { uMaking: this.uniforms.uMaking });
      // aFlow: where along the ribbon, when it starts; aSpine: the middle of the ribbon there.
      shader.vertexShader = `uniform float uMaking;\nattribute vec2 aFlow;\nattribute vec3 aSpine;\n${shader.vertexShader}`.replace(
        '#include <begin_vertex>',
        `
        float head = (uMaking - aFlow.y) / ${(RIBBON_S * 0.72).toFixed(3)};
        float back = head - aFlow.x;
        float body = smoothstep(0.0, 0.05, back) * smoothstep(0.42, 0.12, back) * step(0.0, uMaking - aFlow.y);
        body *= 0.72 + 0.28 * sin(aFlow.x * 46.0 - uMaking * 9.0) + 0.55 * exp(-pow((back - 0.05) / 0.035, 2.0));
        vec3 transformed = aSpine + (position - aSpine) * body;`,
      );
    };
    material.customProgramCacheKey = () => 'making-ribbon';
    return material;
  }

  private makeTools(): void {
    const [wood, brass, steel] = [metal('wood'), metal('brass'), metal('steel')];
    this.metals.push(wood, brass, steel);
    const put = (into: Group, geometry: BufferGeometry, material: Material, y: number): void => {
      const mesh = new Mesh(geometry, material);
      mesh.position.y = y;
      mesh.castShadow = true;
      into.add(mesh);
    };
    // Along +y from the tip that works.
    put(this.loop, new TorusGeometry(0.021, 0.0021, 8, 40).scale(0.8, 1.15, 1), steel, 0.022);
    put(this.loop, new CylinderGeometry(0.0062, 0.0036, 0.04, 20), brass, 0.064);
    put(this.loop, new CylinderGeometry(0.0085, 0.0066, 0.2, 24), wood, 0.182);
    put(this.loop, new SphereGeometry(0.0085, 20, 12), wood, 0.282);
    put(this.needle, new CylinderGeometry(0.0016, 0.0003, 0.06, 12), steel, 0.03);
    put(this.needle, new CylinderGeometry(0.005, 0.0022, 0.03, 20), brass, 0.073);
    put(this.needle, new CylinderGeometry(0.0062, 0.0055, 0.16, 24), wood, 0.166);
    this.group.add(this.loop, this.needle);
  }

  /** The place being worked on at `t`, in heights of the figure, without a jump: what happens near `t` counts most. */
  workAt(t: number, into: Vector3): Vector3 {
    into.set(0, 0, 0);
    let sum = 1e-6;
    for (const { t: when, p } of this.work) {
      const gap = when - t;
      if (gap < -2.4) continue;
      if (gap > 2.4) break;
      const w = Math.exp(-gap * gap * 1.4);
      sum += w;
      into.addScaledVector(p, w);
    }
    if (sum < 1e-3) return into.set(0, 0.5, 0);
    return into.divideScalar(sum);
  }

  /** Draws the moment `t` of the song. The points and the small things in the air follow the clock given; the tools are put here. */
  update(t: number): void {
    const { shape, detail, paint } = this.stage;
    this.wire.visible = t < shape.start + 0.2;
    this.ribbons.visible = t > paint.start - RIBBON_S && t < paint.end;
    this.loop.visible = t > shape.start - 0.5 && t < shape.end + 0.4;
    this.needle.visible = t > detail.start && t < detail.end;
    if (this.loop.visible && this.tool.length > 1) {
      let k = this.tool.findIndex((c) => c.t > t);
      if (k < 0) k = this.tool.length - 1;
      const a = this.tool[Math.max(0, k - 1)]!;
      const b = this.tool[k]!;
      const s = Math.min(1, Math.max(0, (t - a.t) / Math.max(1e-3, b.t - a.t)));
      const way = this.at.copy(this.toolWay[Math.max(0, k - 1)]!).lerp(this.toolWay[k]!, s).normalize();
      this.loop.position.lerpVectors(a.p, b.p, s);
      // It comes and goes with a move of its own.
      const away = Math.max(0, shape.start - t) / 0.5 + Math.max(0, t - shape.end) / 0.4;
      this.loop.position.addScaledVector(way, away * 0.7);
      this.hold(this.loop, way, 0.75 + 0.1 * Math.sin(t * 21));
    }
    if (this.needle.visible && this.pieces.length > 0) {
      let k = this.pieces.findIndex((c) => c.t > t);
      if (k < 0) k = this.pieces.length - 1;
      const a = this.pieces[Math.max(0, k - 1)]!;
      const b = this.pieces[k]!;
      const s = Math.min(1, Math.max(0, (t - a.t) / Math.max(1e-3, b.t - a.t)));
      const go = s * s * (3 - 2 * s);
      this.needle.position.lerpVectors(a.p, b.p, go);
      const way = this.at.copy(this.needle.position).setY(0);
      if (way.lengthSq() < 1e-6) way.set(0, 0, 1);
      way.normalize();
      this.needle.position.addScaledVector(way, 0.05 + 0.16 * Math.sin(Math.PI * go));
      this.hold(this.needle, way, 0.55);
    }
  }

  /** A handle that leaves the figure outwards and up. */
  private hold(tool: Group, way: Vector3, lift: number): void {
    const up = way.clone().multiplyScalar(Math.cos(lift)).setY(Math.sin(lift)).normalize();
    tool.quaternion.setFromUnitVectors(new Vector3(0, 1, 0), up);
  }

  /** Puts the matter of the making on the figure. */
  lend(): void {
    for (const [mesh, { lent }] of this.parts) {
      mesh.material = lent;
      mesh.customDepthMaterial = this.depth;
    }
  }

  /** Gives the figure back as the file made it. */
  release(): void {
    for (const [mesh, { own }] of this.parts) {
      mesh.material = own;
      delete mesh.customDepthMaterial;
    }
  }

  dispose(): void {
    this.release();
    for (const mesh of this.parts.keys()) for (const name of ['aWhen', 'aLump', 'aRest']) mesh.geometry.deleteAttribute(name);
    this.group.removeFromParent();
    for (const one of this.sprays) one.dispose();
    this.group.traverse((node) => (node as Mesh).geometry?.dispose());
    for (const material of [...this.copies.values(), ...this.metals, this.wire.material as Material, this.ribbons.material as Material, this.depth]) material.dispose();
  }
}

interface Ribbon {
  through: Vector3[];
  start: number;
  colour: Color;
}

/** From high up, round the figure, to a place that is hit when the ribbon gets there. */
function ribbonsTo(hits: readonly Hit[], random: () => number): Ribbon[] {
  return Array.from({ length: Math.min(RIBBONS, hits.length) }, (_, i) => {
    const hit = hits[Math.floor(((i + 0.5) * hits.length) / Math.min(RIBBONS, hits.length))]!;
    const end = Math.atan2(hit.p.z, hit.p.x);
    const turn = (i % 2 ? 1 : -1) * (Math.PI * 2.4 + random());
    const wide = Math.hypot(hit.p.x, hit.p.z);
    const through = Array.from({ length: 15 }, (_, k) => {
      const u = k / 14;
      const a = end + turn * (1 - u);
      const r = wide + 0.03 + (0.62 - 0.1 * Math.sin(u * 7)) * (1 - u ** 5) * (0.75 + 0.25 * (1 - u));
      return new Vector3(Math.cos(a) * r, hit.p.y + (1.25 - hit.p.y) * (1 - u) ** 1.3 + 0.07 * Math.sin(u * 11) * (1 - u), Math.sin(a) * r);
    });
    through[14] = hit.p.clone();
    return { through, start: hit.t - RIBBON_S * 0.72, colour: hit.colour };
  });
}

function ribbonGeometry(ribbons: readonly Ribbon[]): BufferGeometry {
  const [STEPS, ROUND, THICK] = [190, 12, 0.017];
  const lists = { position: [] as number[], normal: [] as number[], color: [] as number[], aFlow: [] as number[], aSpine: [] as number[] };
  const index: number[] = [];
  const c = new Vector3();
  const o = new Vector3();
  for (const { through, start, colour } of ribbons) {
    const curve = new CatmullRomCurve3(through, false, 'centripetal');
    const frames = curve.computeFrenetFrames(STEPS, false);
    const first = lists.position.length / 3;
    for (let i = 0; i <= STEPS; i++) {
      curve.getPointAt(i / STEPS, c);
      for (let j = 0; j < ROUND; j++) {
        const a = (j / ROUND) * Math.PI * 2;
        o.copy(frames.normals[i]!).multiplyScalar(Math.cos(a)).addScaledVector(frames.binormals[i]!, Math.sin(a));
        lists.position.push(c.x + o.x * THICK, c.y + o.y * THICK, c.z + o.z * THICK);
        lists.normal.push(o.x, o.y, o.z);
        lists.color.push(colour.r, colour.g, colour.b);
        lists.aFlow.push(i / STEPS, start);
        lists.aSpine.push(c.x, c.y, c.z);
        if (i < STEPS) {
          const p = first + i * ROUND + j;
          const q = first + i * ROUND + ((j + 1) % ROUND);
          index.push(p, q, p + ROUND, q, q + ROUND, p + ROUND);
        }
      }
    }
  }
  const made = new BufferGeometry();
  for (const [name, list] of Object.entries(lists)) made.setAttribute(name, new Float32BufferAttribute(list, name === 'aFlow' ? 2 : 3));
  made.setIndex(index);
  return made;
}
