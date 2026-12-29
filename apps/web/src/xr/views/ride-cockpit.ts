/**
 * The inside of the vehicle the ride view travels in (`ride-cabins.ts` says which and how; `scripts/blender/build_cabins.py` makes them):
 * drawn round the eye of the traveller, in place of the vehicle of the town. The group lives in plate space (a child of the scene root) and
 * follows the route, so it is a pure function of the song time like the vehicle itself. A file is asked for when its vehicle is first
 * boarded; until it has come (or when it cannot) nothing is drawn and the vehicle of the town stays.
 */
import { AdditiveBlending, BufferGeometry, DoubleSide, Group, LatheGeometry, Mesh, MeshStandardMaterial, ShaderMaterial, type Material, Vector2, Vector3 } from 'three';
import { cabinLife, PEOPLE_ABOARD, seatOfEye, type CabinLife } from '@/engine/cabin-life';
import { AIR } from '../lighting/air';
import { addCabinLight, cabinLight, type CabinLight } from '../shapes/cabin-light';
import { GLASS_LIGHT } from '../shapes/city-materials';
import { addMatter, glassMaterial, splitCuts, splitGlass } from '../shapes/matter-shading';
import { spinGlsl } from '../shapes/spin';
import { bakedOf } from '../shapes/baked-lods';
import { DRAW_ORDER } from '../shapes/draw-order';
import { lightenFar } from '../shapes/tiled-mesh';
import { loadModelFile } from '../shapes/model-catalog';
import { CabinDials } from './cabin-dials';
import { HEAD_SPIN, MOST_ABOARD, peopleGeometry, peopleHeads, turnHeads } from './cabin-people';
import { RIDE_CABINS, type CabinKind, type CabinPart, type CabinSpec } from './ride-cabins';

const DEG = Math.PI / 180;

/** What the vehicle does at this instant. */
export interface CabinState {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  readonly hx: number;
  readonly hz: number;
  /** Nose up and lean to the right, radians. */
  readonly pitch?: number;
  readonly roll?: number;
  /** Bend of the way: radians a second, to the right. */
  readonly bend?: number;
  /** Share of its best speed, 0..1. */
  readonly speed?: number;
  /** Metres above the plate, and metres a second upward. */
  readonly alt?: number;
  readonly climb?: number;
}

interface Cabin {
  readonly spec: CabinSpec;
  readonly group: Group;
  readonly light: CabinLight;
  readonly turning: { part: CabinPart; node: Group }[];
  readonly life: CabinLife;
  readonly dials: CabinDials;
  /** Angles of the heads of the people aboard. */
  readonly heads: { value: Float32Array };
  /** The person who sits where the traveller does: drawn only from outside. */
  self: Mesh | null;
  readonly flame: Mesh | null;
  readonly dispose: () => void;
  ready: boolean;
}

/** A burner burns in long breaths: how open it is at time `t` (0..1). Pure. */
export function burnAt(t: number): number {
  const u = ((t % 11) + 11) % 11;
  const open = Math.min(1, Math.max(0, u / 0.25)) * Math.min(1, Math.max(0, (3.4 - u) / 0.3));
  return open * (0.93 + 0.07 * Math.sin(t * 41) * Math.sin(t * 13));
}

/**
 * From a seat the wall of the cabin is nearer than anything the camera of the town may draw (its near plane is a metre and a half of this
 * small world). So the cabin has its own depth: near plane 8 cm, all of it in the first two hundredth of the depth range, before the town. `seat` = world units in
 * one of its metres, 0 when it is seen from outside and lies among the houses.
 */
function seatDepth(material: Material, seat: { value: number }): void {
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey.bind(material);
  const move = `
  if (uSeat > 0.0) { float n = 0.08 * uSeat, f = 60.0 * uSeat; gl_Position.z = 0.005 * (((f + n) / (f - n) + 1.0) * gl_Position.w - 2.0 * f * n / (f - n)) - gl_Position.w; }`;
  material.onBeforeCompile = (shader, renderer) => {
    before.call(material, shader, renderer);
    shader.uniforms.uSeat = seat;
    shader.vertexShader = shader.vertexShader.replace('void main() {', 'uniform float uSeat;\nvoid main() {').replace('#include <project_vertex>', `#include <project_vertex>${move}`).replace('/* seat */', move);
  };
  material.customProgramCacheKey = () => `${key()}-seat`;
}

export class RideCockpit {
  readonly object = new Group();
  private readonly cabins = new Map<CabinKind, Cabin>();
  private readonly time = { value: 0 };
  private readonly seat = { value: 0 };
  private disposed = false;
  private readonly dir = new Vector3();

  constructor() {
    this.object.name = 'ride-cockpit';
    this.object.visible = false;
  }

  /** Whether the inside of this vehicle can be drawn (the host hides the one of the town only then). */
  ready(kind: CabinKind): boolean {
    return this.cabins.get(kind)?.ready ?? false;
  }

  /** Asks for the files of a vehicle before anyone sits in it. */
  prepare(kind: CabinKind): Cabin {
    const known = this.cabins.get(kind);
    if (known) return known;
    const spec = RIDE_CABINS[kind];
    const group = new Group();
    group.name = `ride-cockpit:${kind}`;
    group.visible = false;
    this.object.add(group);
    const light = cabinLight(spec);
    const trash: { dispose(): void }[] = [];
    const flame = spec.fire ? flameMesh(this.time) : null;
    if (flame) seatDepth(flame.material as ShaderMaterial, this.seat);
    const life = cabinLife(spec.file);
    const dials = new CabinDials(life, (m) => seatDepth(m, this.seat));
    group.add(dials.object);
    trash.push(dials);
    const cabin: Cabin = { spec, group, light, turning: [], life, dials, heads: { value: new Float32Array(MOST_ABOARD) }, self: null, flame, ready: false, dispose: () => trash.forEach((x) => x.dispose()) };
    this.cabins.set(kind, cabin);
    if (flame) {
      flame.position.set(...spec.fire!);
      group.add(flame);
      trash.push(flame.geometry, flame.material as ShaderMaterial);
    }
    const matter = (cut: boolean): MeshStandardMaterial => {
      const m = new MeshStandardMaterial({ vertexColors: true });
      addMatter(m, { metres: 1, time: this.time, spin: spinGlsl(spec.file), cut });
      addCabinLight(m, spec, light);
      seatDepth(m, this.seat);
      trash.push(m);
      return m;
    };
    const material = matter(false);
    let holed: MeshStandardMaterial | null = null; // leaves, holograms: rare in a cabin
    const glass = glassMaterial(null, 0.9);
    glass.opacity = 0.1; // looked through from half a metre: clean and clear
    glass.color.set(0xdfeaee);
    seatDepth(glass, this.seat);
    trash.push(glass);
    const show = (geometry: BufferGeometry, into: Group): void => {
      const [rest, panes] = splitGlass(geometry);
      const [body, cut] = splitCuts(rest);
      for (const [g, m] of [[body, material], [cut, cut && (holed ??= matter(true))], [panes, glass]] as const) {
        if (!g || !m) continue;
        const mesh = new Mesh(g, m);
        if (m !== glass) mesh.renderOrder = DRAW_ORDER.cabin; // it hides most of the town
        mesh.receiveShadow = true;
        if (spec.always) { // also seen from the street and from the sky
          mesh.geometry = new BufferGeometry().setIndex(g.index); // (the file stays as it is in the cache of the models)
          for (const [name, a] of Object.entries(g.attributes)) mesh.geometry.setAttribute(name, a);
          const lists = [8, 28, 130, 430].flatMap((from, i) => (bakedOf(g)?.[i] ? [{ from, list: bakedOf(g)![i]! }] : []));
          if (g.index && lists.length > 0) lightenFar(mesh, lists);
        } else mesh.frustumCulled = false;
        into.add(mesh);
      }
    };
    for (const part of spec.parts) {
      const node = new Group();
      node.position.set(...part.at);
      node.rotation.order = 'ZXY';
      node.rotation.z = -part.lean * DEG;
      group.add(node);
      cabin.turning.push({ part, node });
      void loadModelFile(part.file).then((g) => g && !this.disposed && show(g, node));
    }
    this.board(cabin, trash);
    void loadModelFile(spec.file).then((g) => {
      if (!g || this.disposed) return; // no file: the vehicle of the town stays
      show(g, group);
      cabin.ready = true;
    });
    return cabin;
  }

  /** Seats the people of a cabin, once their files have come. */
  private board(cabin: Cabin, trash: { dispose(): void }[]): void {
    const { spec, life, group } = cabin;
    if (!PEOPLE_ABOARD || life.seats.length === 0) return;
    const material = new MeshStandardMaterial({ vertexColors: true });
    addMatter(material, { metres: 1, time: this.time, spin: HEAD_SPIN, cut: false });
    peopleHeads(material, cabin.heads);
    addCabinLight(material, spec, cabin.light);
    seatDepth(material, this.seat);
    trash.push(material);
    const own = seatOfEye(life.seats, spec.eye);
    const names = [...new Set(life.seats.map((s) => s.who))];
    void Promise.all(names.map((who) => loadModelFile(who))).then((files) => {
      if (this.disposed) return;
      const people = new Map(names.map((who, i) => [who, files[i]!]));
      const all = life.seats.slice(0, MOST_ABOARD).map((seat, index) => ({ seat, index }));
      const show = (some: typeof all): Mesh | null => {
        const geometry = peopleGeometry(some, people, spec.eye);
        if (!geometry) return null;
        const mesh = new Mesh(geometry, material);
        mesh.frustumCulled = false;
        mesh.receiveShadow = true;
        group.add(mesh);
        trash.push(geometry);
        return mesh;
      };
      show(all.filter(({ index }) => index !== own));
      cabin.self = show(all.filter(({ index }) => index === own));
    });
  }

  /**
   * Puts the vehicle round the eye at `seat` (plate units), `metre` = plate units in one of its metres. Null hides everything.
   * `inside`: world units in one of its metres when the camera is in it, 0 when it looks at it from outside.
   */
  update(kind: CabinKind | null, seat: CabinState | null, metre: number, t: number, inside = metre): void {
    const cabin = kind && seat ? this.prepare(kind) : null;
    for (const c of this.cabins.values()) c.group.visible = c === cabin && c.ready;
    this.object.visible = !!cabin?.ready;
    if (!cabin || !seat || !cabin.ready) return;
    this.time.value = t;
    this.seat.value = inside;
    const { spec, group, light } = cabin;
    const eye = spec.eye;
    const yaw = Math.atan2(-seat.hz, seat.hx);
    this.object.position.set(seat.x, seat.y, seat.z);
    this.object.rotation.set(seat.roll ?? 0, yaw, seat.pitch ?? 0, 'YZX');
    this.object.scale.setScalar(metre);
    group.position.set(-eye[0], -eye[1], -eye[2]);
    const bend = Math.max(-1.2, Math.min(1.2, seat.bend ?? 0));
    for (const { part, node } of cabin.turning) {
      if (part.turns === 'rotor') node.rotation.y = t * 33.3;
      else node.rotation.x = part.turns === 'propeller' ? t * 41 : bend * 1.5;
    }
    const flight = { speed: seat.speed ?? 0, bend, alt: seat.alt ?? seat.y / metre, climb: seat.climb ?? 0, hx: seat.hx, hz: seat.hz };
    cabin.dials.update(flight, seat.pitch ?? 0, seat.roll ?? 0, t);
    turnHeads(cabin.life.seats, t, cabin.heads.value);
    if (cabin.self) cabin.self.visible = inside === 0;
    // the sun and the lamps
    this.dir.copy(AIR.open ? AIR.sunDir.value : GLASS_LIGHT.sunDir);
    light.sun.value.copy(this.dir).applyQuaternion(this.object.quaternion.clone().invert()).normalize();
    if (AIR.open) light.sunColor.value.copy(AIR.sun).multiplyScalar(AIR.sunPower);
    else light.sunColor.value.set(1, 0.85, 0.7).multiplyScalar(2 * (1 - GLASS_LIGHT.night.value));
    light.glow.value.set(1, 0.78, 0.52).multiplyScalar(spec.glow * (0.12 + 0.88 * GLASS_LIGHT.night.value));
    if (cabin.flame) {
      const burn = burnAt(t);
      light.fire.value.w = burn;
      cabin.flame.visible = burn > 0.02;
      cabin.flame.scale.set(0.8 + 0.2 * burn, burn, 0.8 + 0.2 * burn);
    }
  }

  dispose(): void {
    this.disposed = true;
    for (const c of this.cabins.values()) c.dispose(); // (the geometries stay in the cache of the models)
    this.object.removeFromParent();
  }
}

/** The flame of a balloon: a blue foot, a yellow body, a torn orange tip, two metres high. */
function flameMesh(time: { value: number }): Mesh {
  const outline = [[0.1, 0], [0.15, 0.12], [0.19, 0.4], [0.2, 0.75], [0.17, 1.15], [0.11, 1.6], [0.04, 2], [0, 2.15]].map(([r, y]) => new Vector2(r, y));
  const material = new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: DoubleSide,
    blending: AdditiveBlending,
    uniforms: { uTime: time },
    vertexShader: `uniform float uTime; varying float vUp; varying vec3 vN, vV;
void main() {
  vUp = position.y / 2.15;
  vec3 p = position;
  p.xz *= 1.0 + 0.16 * vUp * sin(uTime * 31.0 + p.y * 9.0);
  p.x += 0.07 * vUp * vUp * sin(uTime * 23.0 + p.y * 5.0);
  p.z += 0.07 * vUp * vUp * cos(uTime * 19.0 + p.y * 6.0);
  vec4 q = modelViewMatrix * vec4(p, 1.0);
  vN = normalMatrix * normal; vV = -q.xyz;
  gl_Position = projectionMatrix * q;
  /* seat */
}`,
    fragmentShader: `varying float vUp; varying vec3 vN, vV;
void main() {
  float core = pow(abs(dot(normalize(vN), normalize(vV))), 1.6);
  vec3 c = mix(vec3(0.12, 0.32, 1.0), vec3(1.0, 0.72, 0.28), smoothstep(0.02, 0.22, vUp));
  c = mix(c, vec3(1.0, 0.34, 0.06), smoothstep(0.45, 1.0, vUp));
  gl_FragColor = vec4(c * 1.9, core * (1.0 - smoothstep(0.55, 1.0, vUp)) * 0.85);
}`,
  });
  const mesh = new Mesh(new LatheGeometry(outline, 24), material);
  mesh.frustumCulled = false;
  return mesh;
}
