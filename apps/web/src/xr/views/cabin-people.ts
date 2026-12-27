/**
 * The people aboard (`engine/cabin-life.ts` says who sits where and where they look). Seen from a seat they are one mesh in the frame of the
 * cabin, so that the light of the cabin falls on them too: whole within an arm's reach, in their plain form further back. Round a town they are
 * instances that follow their craft, and nothing beyond the distance where a head is a pixel.
 */
import { BufferAttribute, BufferGeometry, Euler, Matrix4, Quaternion, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { cabinLife, headTurn, type CabinLife, type CabinSeat } from '@/engine/cabin-life';
import type { Pose } from '@/engine/motion';
import { lodGeometries } from '../shapes/lod-twins';
import { MATTER, MATTER_ATTRIBUTE } from '../shapes/matter-shading';
import { MatterSwarm, TOWN_METRE } from './matter-swarm';

/** Real metres up to which someone is drawn whole, seen from the seat of the traveller. */
export const WHOLE_REACH = 2;
/** Round a town: whole up to here, in plain form up to there, then nothing (real metres). */
export const CREW_REACH = { near: 5, gone: 160 } as const;
/** Most people one cabin may hold: the size of the uniform array of their heads. */
export const MOST_ABOARD = 24;

/** Dyes of the clothes, so that two copies of a person in one cabin are not twins. The first keeps the colours of the file. */
const DYES: readonly (readonly [number, number, number])[] = [[1, 1, 1], [0.55, 0.72, 1.05], [1.05, 0.86, 0.6], [0.62, 0.9, 0.7], [0.95, 0.62, 0.66]];

/** The frame of a seat in its cabin. */
export function seatMatrix({ at, forward, up }: Pick<CabinSeat, 'at' | 'forward' | 'up'>, into = new Matrix4()): Matrix4 {
  const x = new Vector3(...forward);
  const y = new Vector3(...up);
  return into.makeBasis(x, y, new Vector3().crossVectors(x, y)).setPosition(...at);
}

const PARTS = [['position', 3], ['normal', 3], ['color', 3], [MATTER_ATTRIBUTE, 1]] as const;

/** One person at their place: only the vertices of that level of detail, plain floats, with what the neck needs to turn (`mwNeck`: pivot and share, `mwHead`: axis and seat). */
export function seatedGeometry(person: BufferGeometry, seat: CabinSeat, index: number, whole: boolean, dye = 0): BufferGeometry {
  const level = lodGeometries(person)[whole ? 0 : 1];
  const count = level.index ? level.index.count : level.getAttribute('position').count;
  const known = new Map<number, number>();
  const corners = new Uint32Array(count);
  for (let i = 0; i < count; i += 1) {
    const from = level.index ? level.index.getX(i) : i;
    let to = known.get(from);
    if (to === undefined) known.set(from, (to = known.size));
    corners[i] = to;
  }
  const out = new BufferGeometry();
  for (const [name, size] of PARTS) {
    const source = person.getAttribute(name);
    const values = new Float32Array(known.size * size);
    for (const [from, to] of known) for (let k = 0; k < size; k += 1) values[to * size + k] = source.getComponent(from, k);
    out.setAttribute(name, new BufferAttribute(values, size));
  }
  out.setIndex(new BufferAttribute(corners, 1));
  const [r, g, b] = DYES[dye % DYES.length]!;
  const color = out.getAttribute('color');
  const matter = out.getAttribute(MATTER_ATTRIBUTE);
  for (let i = 0; i < known.size; i += 1) if (Math.round(matter.getX(i)) === MATTER.cloth) color.setXYZ(i, color.getX(i) * r, color.getY(i) * g, color.getZ(i) * b);
  const neck = cabinLife(seat.who).neck ?? ([0, 9, 0, 1] as const);
  const place = seatMatrix(seat);
  const pivot = new Vector3(neck[0], neck[1], neck[2]).applyMatrix4(place);
  const position = out.getAttribute('position');
  const turn = new Float32Array(known.size * 4);
  const head = new Float32Array(known.size * 4);
  for (let i = 0; i < known.size; i += 1) {
    const s = Math.min(1, Math.max(0, (position.getY(i) - neck[1]) / neck[3]));
    turn.set([pivot.x, pivot.y, pivot.z, s * s * (3 - 2 * s)], i * 4);
    head.set([...seat.up, index], i * 4);
  }
  out.setAttribute('mwNeck', new BufferAttribute(turn, 4));
  out.setAttribute('mwHead', new BufferAttribute(head, 4));
  return out.applyMatrix4(place);
}

/** Everybody aboard in one geometry, in the frame of the cabin; null when no file has come. `seats` keep their own number for the turn of the head. */
export function peopleGeometry(seats: readonly { readonly seat: CabinSeat; readonly index: number }[], files: ReadonlyMap<string, BufferGeometry | null>, eye: readonly [number, number, number]): BufferGeometry | null {
  const met = new Map<string, number>();
  const parts: BufferGeometry[] = [];
  for (const { seat, index } of seats) {
    const person = files.get(seat.who);
    if (!person) continue;
    const dye = seat.who.startsWith('guest') ? (met.get(seat.who) ?? 0) : 0;
    met.set(seat.who, dye + 1);
    const far = Math.hypot(seat.at[0] - eye[0], seat.at[1] - eye[1], seat.at[2] - eye[2]);
    parts.push(seatedGeometry(person, seat, index, far < WHOLE_REACH, dye));
  }
  return parts.length ? mergeGeometries(parts) : null;
}

/** GLSL of the turning head, for the `spin` of `addMatter`; `peopleHeads` gives it its uniform. */
export const HEAD_SPIN = {
  key: 'heads-v1',
  normal: 'objectNormal = mwNod(objectNormal);',
  glsl: 'transformed = mwNeck.xyz + mwNod(transformed - mwNeck.xyz);',
} as const;

/** Call it after `addMatter`: declares the neck and the angles of the heads. */
export function peopleHeads(material: MeshStandardMaterial, angles: { value: Float32Array }): void {
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey.bind(material);
  material.onBeforeCompile = (shader, renderer) => {
    before.call(material, shader, renderer);
    shader.uniforms.uHeads = angles;
    shader.vertexShader = shader.vertexShader.replace(
      'void main() {',
      `attribute vec4 mwNeck, mwHead;
uniform float uHeads[${MOST_ABOARD}];
vec3 mwNod(vec3 v) {
  float a = uHeads[int(mwHead.w + 0.5)] * mwNeck.w, c = cos(a), s = sin(a);
  return v * c + cross(mwHead.xyz, v) * s + mwHead.xyz * dot(mwHead.xyz, v) * (1.0 - c);
}
void main() {`,
    );
  };
  material.customProgramCacheKey = () => `${key()}-heads`;
}

/** The angles of all heads of a cabin at time `t`. */
export function turnHeads(seats: readonly CabinSeat[], t: number, into: Float32Array): void {
  seats.forEach((seat, i) => {
    if (i < into.length) into[i] = headTurn(seat, t, i);
  });
}

/** Crews and travellers of the craft of a town: a swarm for each person, filled again at every picture from the poses of the craft. */
export class CrewSwarms {
  private readonly swarms = new Map<string, MatterSwarm>();
  private readonly counts = new Map<string, number>();
  private readonly q = new Quaternion();
  private readonly whole = new Matrix4();
  private readonly seat = new Matrix4();
  private readonly turn = new Euler();
  private readonly at = new Vector3();
  private readonly mid = new Vector3();

  /** `files`: the craft of the town, one entry for each. */
  constructor(parent: Object3D, files: readonly string[], time: { value: number }) {
    const wanted = new Map<string, number>();
    for (const file of files) for (const { who } of cabinLife(file).seats) wanted.set(who, (wanted.get(who) ?? 0) + 1);
    for (const [who, n] of wanted) this.swarms.set(who, new MatterSwarm(parent, who, n, { time, reach: [CREW_REACH.near, CREW_REACH.gone], gone: true }));
  }

  begin(): void {
    this.counts.clear();
  }

  /** Seats the people of `file` in the craft that stands at `pose` (the middle of its box, at its lowest), `size` times its real size. */
  board(file: string, pose: Pose, size: number): void {
    const life: CabinLife = cabinLife(file);
    if (life.seats.length === 0) return;
    const metre = TOWN_METRE * size;
    this.whole.makeRotationFromEuler(this.turn.set(pose.roll ?? 0, -pose.yaw, pose.pitch ?? 0, 'YZX'));
    for (const seat of life.seats) {
      const swarm = this.swarms.get(seat.who);
      if (!swarm) continue;
      seatMatrix(seat, this.seat);
      this.at.set(...seat.at).sub(this.mid.set(...life.mid)).applyMatrix4(this.whole);
      this.seat.setPosition(0, 0, 0).premultiply(this.whole);
      this.at.add(this.mid.set(...cabinLife(seat.who).mid).applyMatrix4(this.seat)).multiplyScalar(metre);
      this.turn.setFromQuaternion(this.q.setFromRotationMatrix(this.seat), 'YZX');
      const i = this.counts.get(seat.who) ?? 0;
      this.counts.set(seat.who, i + 1);
      swarm.place(i, pose.x + this.at.x, pose.y + this.at.y, pose.z + this.at.z, this.turn.y, { size, pitch: this.turn.z, roll: this.turn.x });
    }
  }

  end(): void {
    for (const [who, swarm] of this.swarms) {
      swarm.count = this.counts.get(who) ?? 0;
      swarm.sync();
    }
  }

  drawCalls(): number {
    return [...this.swarms.values()].reduce((n, s) => n + s.drawCalls(), 0);
  }

  dispose(): void {
    for (const swarm of this.swarms.values()) swarm.dispose();
  }
}
