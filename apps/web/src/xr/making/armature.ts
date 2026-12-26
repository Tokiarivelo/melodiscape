/** The wire a sculptor starts from: two strands twisted together along the bones, a cage for the head. Lengths in heights of the figure. */
import { BufferGeometry, CatmullRomCurve3, Float32BufferAttribute, Vector3 } from 'three';

export interface Wire {
  /** Points the wire goes through, from where it starts. */
  readonly through: readonly Vector3[];
  /** Which stroke of the song draws it; wires of one stroke go together. */
  readonly stroke: number;
  readonly thick: number;
  readonly closed?: boolean;
}

export type Joints = ReadonlyMap<string, Vector3>;

const between = (a: Vector3, b: Vector3, k: number): Vector3 => a.clone().lerp(b, k);

/** The wires of a figure, in the order they are drawn. `skull`: middle and half sizes of its head. */
export function wiresOf(joints: Joints, skull: { middle: Vector3; half: Vector3 } | null, floor: number): Wire[] {
  const wires: Wire[] = [];
  const at = (name: string): Vector3 | null => joints.get(name) ?? null;
  const chain = (names: readonly string[], stroke: number, thick: number, before: readonly Vector3[] = [], after: readonly Vector3[] = []): void => {
    const through = [...before, ...names.map(at).filter((p): p is Vector3 => p !== null), ...after];
    if (through.length >= 2) wires.push({ through, stroke, thick });
  };
  const hips = at('body') ?? at('spine') ?? new Vector3(0, 0.3, 0);
  for (const side of ['r', 'l']) {
    const foot = at(`foot_${side}`);
    // From a staple in the plinth, up the leg.
    chain([`foot_${side}`, `shin_${side}`, `thigh_${side}`], side === 'r' ? 0 : 1, 0.0075, foot ? [new Vector3(foot.x, floor, foot.z)] : [], [hips]);
  }
  const chest = at('chest');
  const head = at('head');
  chain(['spine', 'chest', 'head'], 2, 0.0085, [hips], skull ? [skull.middle.clone().setY(skull.middle.y + 0.3 * skull.half.y)] : []);
  for (const side of ['r', 'l']) {
    chain([`arm_${side}`, `fore_${side}`, `hand_${side}`], side === 'r' ? 3 : 4, 0.007, chest ? [chest] : []);
    for (const finger of ['thumb', 'index', 'middle', 'ring', 'little']) {
      const [a, b] = [at(`${finger}_${side}`), at(`${finger}2_${side}`)];
      const hand = at(`hand_${side}`);
      if (a && b && hand) wires.push({ through: [hand, a, b, between(a, b, 1.9)], stroke: side === 'r' ? 5 : 6, thick: 0.0032 });
    }
  }
  if (skull && head) {
    const { middle, half } = skull;
    const ring = (turn: number, tilt: number, share: number, stroke: number): void => {
      const through = Array.from({ length: 14 }, (_, i) => {
        const a = (i / 14) * Math.PI * 2;
        const p = tilt === 0 ? new Vector3(Math.cos(a) * Math.cos(turn), Math.sin(a), Math.cos(a) * Math.sin(turn)) : new Vector3(Math.cos(a) * Math.sqrt(1 - share * share), share, Math.sin(a) * Math.sqrt(1 - share * share));
        return p.multiply(half).multiplyScalar(0.84).add(middle);
      });
      wires.push({ through, stroke, thick: 0.0042, closed: true });
    };
    [0, 0.25, 0.5, 0.75].forEach((k, i) => ring(k * Math.PI, 0, 0, 7 + (i % 3)));
    [0, 0.55, -0.55].forEach((share, i) => ring(0, 1, share, 8 + (i % 3)));
  }
  return wires;
}

const SIDES = 7;
/** Turns of the two strands round each other in one height. */
const TWIST = 58;

/** One geometry for all the wires; `aAlong` is when each point is drawn, in seconds. `starts`: when each stroke begins, `long`: seconds it takes. */
export function wireGeometry(wires: readonly Wire[], when: (stroke: number) => { start: number; long: number }): BufferGeometry {
  const position: number[] = [];
  const normal: number[] = [];
  const along: number[] = [];
  const index: number[] = [];
  const side = new Vector3();
  const up = new Vector3();
  const out = new Vector3();
  const centre = new Vector3();
  for (const { through, stroke, thick, closed = false } of wires) {
    const curve = new CatmullRomCurve3([...through], closed, 'centripetal');
    const long = curve.getLength();
    const steps = Math.max(8, Math.ceil(long / 0.0045));
    const frames = curve.computeFrenetFrames(steps, closed);
    const { start, long: seconds } = when(stroke);
    for (let strand = 0; strand < 2; strand++) {
      const first = position.length / 3;
      for (let i = 0; i <= steps; i++) {
        const u = i / steps;
        curve.getPointAt(u, centre);
        const k = Math.min(i, frames.normals.length - 1);
        side.copy(frames.normals[k]!);
        up.copy(frames.binormals[k]!);
        const turn = u * long * TWIST * Math.PI + strand * Math.PI;
        centre.addScaledVector(side, Math.cos(turn) * thick * 0.52).addScaledVector(up, Math.sin(turn) * thick * 0.52);
        for (let j = 0; j < SIDES; j++) {
          const a = (j / SIDES) * Math.PI * 2;
          out.copy(side).multiplyScalar(Math.cos(a)).addScaledVector(up, Math.sin(a));
          normal.push(out.x, out.y, out.z);
          position.push(centre.x + out.x * thick * 0.55, centre.y + out.y * thick * 0.55, centre.z + out.z * thick * 0.55);
          along.push(start + u * seconds);
          if (i < steps) {
            const p = first + i * SIDES + j;
            const q = first + i * SIDES + ((j + 1) % SIDES);
            index.push(p, q, p + SIDES, q, q + SIDES, p + SIDES);
          }
        }
      }
    }
  }
  const made = new BufferGeometry();
  made.setAttribute('position', new Float32BufferAttribute(position, 3));
  made.setAttribute('normal', new Float32BufferAttribute(normal, 3));
  made.setAttribute('aAlong', new Float32BufferAttribute(along, 1));
  made.setIndex(index);
  return made;
}
