/**
 * What the fight breaks. A body that falls cracks the floor where it falls, the harder the more; the heap at each end of the stage takes three bodies before it is down. Stones fly by the laws of a throw,
 * roll once and stay where they lie. All of it is worked out from the age of each mark (`Ruin`) and nothing else: the same moment gives the same picture, forwards, backwards or on two devices.
 */
import { BoxGeometry, BufferAttribute, Color, DynamicDrawUsage, Group, IcosahedronGeometry, InstancedBufferAttribute, InstancedMesh, Matrix4, MeshLambertMaterial, PlaneGeometry, Quaternion, ShaderMaterial, Vector3, type BufferGeometry, type PerspectiveCamera } from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { DuelState, Ruin } from '../../engine/duel/types';

const MARKS = 14;
const STONES = 14;
const PUFFS = 7;
const HEAP = 12;
/** Heights a second, each second. */
const FALLS = 9.5;
/** Where the heaps stand, from the middle of the stage. */
const END = 3.06;
/** Under this a mark is dust only. */
const CRACKS = 0.22;
const DUST_S = 1.1;

const VERTEX = /* glsl */ `
attribute vec3 told;
varying vec2 vAt;
varying vec3 vTold;
void main() {
  vAt = position.xy * 2.0;
  vTold = told;
  gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0);
}`;
/** Told: seed, power, seconds. Cracks are the borders of cells, cut by a ragged edge, crushed in the middle; their near side catches a little light. */
const CRACKED = /* glsl */ `
uniform vec3 dark;
uniform vec3 lit;
varying vec2 vAt;
varying vec3 vTold;
vec2 hash(vec2 p) { p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3))); return fract(sin(p + vTold.x * 57.0) * 43758.5453); }
float border(vec2 p) {
  vec2 cell = floor(p), at = fract(p);
  float first = 8.0, second = 8.0;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec2 to = vec2(float(x), float(y));
    float d = length(to + hash(cell + to) - at);
    if (d < first) { second = first; first = d; } else second = min(second, d);
  }
  return second - first;
}
void main() {
  float far = length(vAt);
  float turn = atan(vAt.y, vAt.x);
  float ragged = 0.66 + 0.2 * sin(turn * 3.0 + vTold.x * 40.0) + 0.14 * sin(turn * 7.0 + vTold.x * 90.0);
  float open = ragged * min(1.0, 0.3 + vTold.z * 9.0);
  float left = clamp(1.0 - far / open, 0.0, 1.0);
  if (left <= 0.0) discard;
  // Cells are long towards the middle: what breaks breaks outwards.
  vec2 p = vAt * (2.6 + 1.6 * vTold.y) / (0.45 + far);
  float wide = (0.05 + 0.17 * vTold.y) * left;
  float line = 1.0 - smoothstep(wide * 0.4, wide, border(p));
  float edge = 1.0 - smoothstep(wide * 0.4, wide * 1.5, border(p + vec2(0.05, 0.09)));
  float crushed = smoothstep(0.62, 1.0, left) * vTold.y * 0.7;
  float hole = clamp(max(line, crushed), 0.0, 1.0);
  float shine = clamp(edge - line, 0.0, 1.0) * 0.85;
  float cover = max(hole, shine) * smoothstep(0.0, 0.25, left);
  gl_FragColor = vec4(mix(lit, dark, hole / max(0.001, hole + shine)), cover * 0.92);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
/** Told: seed, how much is left, nothing. */
const DUST = /* glsl */ `
uniform vec3 lit;
varying vec2 vAt;
varying vec3 vTold;
void main() {
  float far = length(vAt + 0.12 * sin(vAt.yx * 5.0 + vTold.x * 30.0));
  gl_FragColor = vec4(lit, vTold.y * smoothstep(1.0, 0.1, far));
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

const share = (n: number): number => {
  const x = Math.sin(n * 91.7 + 13.1) * 43758.5453;
  return x - Math.floor(x);
};
export interface Flight {
  readonly along: number;
  readonly up: number;
  /** Seconds it has turned: it stops with the stone. */
  readonly turned: number;
}
/** A stone thrown at `away` and `up` heights a second from `high`: it falls, jumps once, and lies. */
export function flightOf(t: number, away: number, up: number, high = 0): Flight {
  const lands = (up + Math.sqrt(up * up + 2 * FALLS * high)) / FALLS;
  if (t < lands) return { along: away * t, up: Math.max(0, high + up * t - (FALLS * t * t) / 2), turned: t };
  const again = 0.32 * (FALLS * lands - up);
  const hop = Math.min(t - lands, (2 * again) / FALLS);
  return { along: away * (lands + 0.45 * hop), up: Math.max(0, again * hop - (FALLS * hop * hop) / 2), turned: lands + 0.6 * hop };
}

/** One stone or one box of a heap: from the end of the stage outwards, above the floor, to the back; its size, and the blow that takes it down. */
type Piece = readonly [out: number, up: number, back: number, size: number, falls: number];
const ROCKS: readonly Piece[] = [
  [0, 0.12, 0.05, 0.2, 3], [0.1, 0.12, -0.32, 0.22, 3], [0.02, 0.1, 0.36, 0.17, 2], [0.3, 0.14, -0.1, 0.24, 3], [0.28, 0.12, 0.28, 0.2, 3], [0.04, 0.34, -0.14, 0.19, 2],
  [0.12, 0.36, 0.14, 0.18, 2], [0.32, 0.38, -0.02, 0.2, 2], [0.1, 0.33, -0.4, 0.14, 1], [0.1, 0.56, -0.02, 0.17, 1], [0.24, 0.62, -0.16, 0.13, 1], [0.2, 0.3, 0.4, 0.12, 1],
];
/** On a stage nobody finds a rock, nor on a wharf, a roof or a wooden deck: cases and crates, stacked. */
const CASES: readonly Piece[] = [
  [0.08, 0.17, -0.3, 0.34, 3], [0.06, 0.17, 0.06, 0.34, 3], [0.08, 0.17, 0.42, 0.34, 2], [0.44, 0.17, -0.12, 0.34, 3], [0.44, 0.17, 0.26, 0.34, 3], [0.1, 0.47, -0.16, 0.26, 2],
  [0.1, 0.47, 0.14, 0.26, 2], [0.42, 0.49, 0.04, 0.3, 2], [0.12, 0.45, 0.42, 0.22, 1], [0.14, 0.72, -0.04, 0.24, 1], [0.4, 0.74, 0.08, 0.2, 1], [0.12, 0.42, -0.42, 0.18, 1],
];
const BUILT: ReadonlySet<string> = new Set(['feo', 'fanilo', 'jack', 'sakamanga']);

function stone(): BufferGeometry {
  const g = new IcosahedronGeometry(0.5, 0);
  const p = g.getAttribute('position');
  // The same corner is written once for each face: moved by where it is, it moves as one.
  for (let i = 0; i < p.count; i++) {
    const k = 0.78 + 0.44 * share(Math.round(p.getX(i) * 50) + 7 * Math.round(p.getY(i) * 50) + 31 * Math.round(p.getZ(i) * 50));
    p.setXYZ(i, p.getX(i) * k, p.getY(i) * k * 0.82, p.getZ(i) * k);
  }
  g.computeVertexNormals();
  return g;
}

/** A flight case: dark board, bars of metal along its edges. */
function flightCase(): BufferGeometry {
  const painted = (g: BufferGeometry, light: number): BufferGeometry => g.setAttribute('color', new BufferAttribute(new Float32Array(g.getAttribute('position').count * 3).fill(light), 3));
  const parts = [painted(new BoxGeometry(0.96, 0.96, 0.96), 1)];
  for (const a of [-0.48, 0.48]) for (const b of [-0.48, 0.48]) {
    parts.push(painted(new BoxGeometry(1, 0.05, 0.05).translate(0, a, b), 5), painted(new BoxGeometry(0.05, 1, 0.05).translate(a, 0, b), 5), painted(new BoxGeometry(0.05, 0.05, 1).translate(a, b, 0), 5));
  }
  const whole = mergeGeometries(parts);
  for (const part of parts) part.dispose();
  return whole;
}

export class FightRuin {
  readonly group = new Group();
  private readonly lit = { value: new Color(0.3, 0.3, 0.32) };
  private readonly dark = { value: new Color(0.01, 0.01, 0.012) };
  private readonly matter = new MeshLambertMaterial({ flatShading: true });
  private readonly cracks: InstancedMesh<PlaneGeometry, ShaderMaterial>;
  private readonly dust: InstancedMesh<PlaneGeometry, ShaderMaterial>;
  private readonly stones: InstancedMesh<BufferGeometry, MeshLambertMaterial>;
  private readonly heaps: InstancedMesh<BufferGeometry, MeshLambertMaterial>;
  private readonly made = new MeshLambertMaterial({ flatShading: true });
  private pieces = ROCKS;
  private boxes = false;
  private readonly m = new Matrix4();
  private readonly at = new Vector3();
  private readonly q = new Quaternion();
  private readonly axis = new Vector3();
  private readonly size = new Vector3();

  constructor(
    /** Stones of each mark: a weak card gets half of them. */
    private readonly most: number = STONES,
  ) {
    const flat = (fragmentShader: string, count: number, uniforms: ShaderMaterial['uniforms']): InstancedMesh<PlaneGeometry, ShaderMaterial> => {
      const g = new PlaneGeometry(1, 1);
      g.setAttribute('told', new InstancedBufferAttribute(new Float32Array(3 * count), 3).setUsage(DynamicDrawUsage));
      return new InstancedMesh(g, new ShaderMaterial({ uniforms, vertexShader: VERTEX, fragmentShader, transparent: true, depthWrite: false }), count);
    };
    this.cracks = flat(CRACKED, MARKS, { dark: this.dark, lit: this.lit });
    this.dust = flat(DUST, (MARKS + 2) * PUFFS, { lit: this.lit });
    this.stones = new InstancedMesh(stone(), this.matter, MARKS * STONES);
    this.heaps = new InstancedMesh(stone(), this.made, 2 * HEAP);
    this.cracks.renderOrder = -0.95;
    this.dust.renderOrder = 6;
    for (const mesh of [this.cracks, this.dust, this.stones, this.heaps]) this.add(mesh);
  }
  private add(mesh: InstancedMesh): void {
    mesh.frustumCulled = false;
    mesh.count = 0;
    mesh.instanceMatrix.setUsage(DynamicDrawUsage);
    if (mesh.material instanceof MeshLambertMaterial) {
      mesh.castShadow = mesh.receiveShadow = true;
      for (let i = 0; i < mesh.instanceMatrix.count; i++) mesh.setColorAt(i, new Color().setScalar(0.72 + 0.5 * share(i + 0.3)));
    }
    this.group.add(mesh);
  }

  /** `ground`: the colour of the floor of the place, as light; `name`: what it is, for what its heaps are made of. */
  fit(height: number, ground: readonly [number, number, number] | null, name = ''): void {
    this.group.scale.setScalar(height);
    // The floor of a place is told as it is lit, dark; broken, it is the same matter without its dirt.
    const [r, g, b] = ground ?? [0.035, 0.036, 0.045];
    this.matter.color.setRGB(r * 2.4 + 0.06, g * 2.4 + 0.06, b * 2.4 + 0.06);
    this.lit.value.setRGB(r * 3.4 + 0.04, g * 3.4 + 0.04, b * 3.4 + 0.04);
    this.dark.value.setRGB(r * 0.12, g * 0.12, b * 0.12);
    const boxes = BUILT.has(name);
    this.made.color.copy(this.matter.color).multiplyScalar(boxes ? 0.32 : 0.55);
    this.made.vertexColors = boxes;
    this.made.needsUpdate = true;
    this.pieces = boxes ? CASES : ROCKS;
    if (boxes === this.boxes) return;
    this.boxes = boxes;
    this.heaps.geometry.dispose();
    this.heaps.geometry = boxes ? flightCase() : stone();
  }

  show({ ruins = [], heaps }: Pick<DuelState, 'ruins' | 'heaps'>, camera: PerspectiveCamera): void {
    this.cracks.count = this.dust.count = this.stones.count = this.heaps.count = 0;
    for (const ruin of ruins.slice(-MARKS)) this.broken(ruin, camera);
    heaps?.forEach((ages, side) => this.heap(ages, side ? 1 : -1, camera));
    for (const mesh of [this.cracks, this.dust, this.stones, this.heaps]) {
      mesh.visible = mesh.count > 0;
      mesh.instanceMatrix.needsUpdate = true;
      const told = mesh.geometry.getAttribute('told');
      if (told) told.needsUpdate = true;
    }
  }

  dispose(): void {
    this.group.removeFromParent();
    for (const mesh of [this.cracks, this.dust, this.stones, this.heaps]) {
      mesh.geometry.dispose();
      (mesh.material as ShaderMaterial | MeshLambertMaterial).dispose();
      mesh.dispose();
    }
  }

  private put(mesh: InstancedMesh, told?: readonly [number, number, number]): void {
    const i = mesh.count++;
    mesh.setMatrixAt(i, this.m.compose(this.at, this.q, this.size));
    if (told) (mesh.geometry.getAttribute('told') as InstancedBufferAttribute).setXYZ(i, ...told);
  }
  private smoke(x: number, y: number, power: number, age: number, seed: number, camera: PerspectiveCamera): void {
    if (age >= DUST_S) return;
    const gone = age / DUST_S;
    this.q.copy(camera.quaternion);
    for (let k = 0; k < PUFFS; k++) {
      const [a, b, c] = [share(seed * 97 + k), share(seed * 53 + k * 3), share(seed * 31 + k * 7)];
      const way = (k / PUFFS) * 2 - 1 + 0.3 * (a - 0.5);
      const far = (0.12 + 0.62 * power) * (1 - (1 - gone) ** 3);
      this.at.set(x + way * far, y + 0.05 + (0.05 + 0.2 * b) * power * Math.sqrt(gone), 0.12 + 0.3 * (c - 0.4) * far);
      this.size.setScalar((0.12 + 0.34 * power) * (0.45 + 0.9 * Math.sqrt(gone)) * (0.7 + 0.6 * b));
      this.put(this.dust, [a, (0.2 + 0.35 * power) * (1 - gone) ** 2 * Math.min(1, age * 40), 0]);
    }
  }
  private broken({ x, power, age, seed }: Ruin, camera: PerspectiveCamera): void {
    this.smoke(x, 0, power, age, seed, camera);
    if (power < CRACKS) return;
    const wide = 0.45 + 1.25 * power;
    this.at.set(x, 0.004 + 0.0004 * seed, 0);
    this.q.setFromAxisAngle(this.axis.set(1, 0, 0), -Math.PI / 2);
    this.size.set(wide, 0.62 * wide, 1);
    this.put(this.cracks, [seed, power, age]);
    const many = Math.min(this.most, Math.round(2 + 14 * power));
    for (let k = 0; k < many; k++) {
      const [a, b, c, d] = [share(seed * 211 + k * 5), share(seed * 101 + k * 11), share(seed * 71 + k * 17), share(seed * 41 + k * 23)];
      const turn = 2 * Math.PI * ((k + a) / many);
      // A few plates are only lifted at the rim, where the floor gave way; the rest flies.
      const plate = power > 0.5 && k % 4 === 0;
      const big = plate ? 0.1 + 0.1 * power * b : 0.022 + 0.06 * power * b * b;
      const { along, up, turned } = plate ? { along: 0.02, up: 0, turned: 0 } : flightOf(age, (0.25 + 0.75 * c) * (0.4 + power), (0.9 + 1.5 * d) * (0.45 + 0.75 * power));
      const far = 0.2 * wide + along;
      this.at.set(x + Math.cos(turn) * far, plate ? big * 0.12 * Math.min(1, age * 14) : up + 0.3 * big, Math.sin(turn) * far * 0.62);
      if (plate) this.q.setFromAxisAngle(this.axis.set(Math.sin(turn), 0, -Math.cos(turn)), -(0.25 + 0.35 * b) * Math.min(1, age * 14));
      else this.q.setFromAxisAngle(this.axis.set(a - 0.5, b - 0.4, c - 0.5).normalize(), 6 * a + 11 * turned);
      this.size.set(big * (1 + 0.5 * a), plate ? big * 0.32 : big, big * (0.8 + 0.5 * c));
      this.put(this.stones);
    }
  }
  private heap(ages: readonly number[], way: number, camera: PerspectiveCamera): void {
    const last = ages.at(-1);
    if (last !== undefined) this.smoke(way * (END - 0.1), 0.3, 0.8, last, 0.37 * ages.length, camera);
    // What still stands trembles under each blow.
    const shaken = last === undefined ? 0 : 0.03 * Math.exp(-9 * last) * Math.sin(95 * last);
    for (const [k, [out, up, back, big, falls]] of this.pieces.entries()) {
      const age = ages[falls - 1];
      const [a, b, c] = [share(k * 3.1 + way), share(k * 7.7 + way), share(k * 11.3 + way)];
      this.size.set(big * (1 + 0.25 * a), big * (this.boxes ? 0.92 : 0.9 + 0.25 * b), big * (1 + 0.2 * c));
      const rest = this.boxes ? (a - 0.5) * 0.35 : 6.28 * a;
      if (age === undefined) {
        this.at.set(way * (END + out) + shaken * (0.4 + up), up, back);
        this.q.setFromAxisAngle(this.boxes ? this.axis.set(0, 1, 0) : this.axis.set(a - 0.5, 1, c - 0.5).normalize(), rest);
      } else {
        // Pushed away from the stage and to the sides, the front ones over the edge of the line.
        const { along, up: high, turned } = flightOf(age, 0.5 + 0.8 * b, 0.5 + 1.2 * c, Math.max(0, up - big * 0.4));
        const side = back >= 0 ? 1 : -1;
        this.at.set(way * (END + out + along * 0.7), high + big * 0.4, back + side * along * 0.55);
        this.q.setFromAxisAngle(this.axis.set(side * 0.8, a - 0.5, -way).normalize(), this.boxes ? (Math.PI / 2) * Math.min(1, turned * 1.6) : rest + 6 * turned);
      }
      this.put(this.heaps);
    }
  }
}
