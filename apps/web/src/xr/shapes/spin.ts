/**
 * Propellers that turn without a mesh of their own (`engine/propellers.ts` says where they are): the vertices that lie in the disc of a propeller are
 * turned about its axis by the vertex shader, from the clock of the song. No file, no draw call and no matrix more, at every level of detail.
 */
import { PROPELLERS, STANCE, type Propeller } from '@/engine/propellers';

/** How thick a disc is, as a share of its radius: blades and spinner (`propeller` in `build_aircraft.py`), and nothing of the engine behind. */
export const DISC_DEEP = 0.3;

const f = (x: number): string => x.toFixed(5);
const vec = (v: readonly number[]): string => `vec3(${v.map(f).join(', ')})`;
/** `v.xy` turned by `angle`: a tail-wheel plane stands nose up in its file, its axis with it. */
const tip = (v: string, angle: number): string => (angle === 0 ? '' : `${v}.xy = mat2(${f(Math.cos(angle))}, ${f(Math.sin(angle))}, ${f(-Math.sin(angle))}, ${f(Math.cos(angle))}) * ${v}.xy;`);

/** `unit`: length of a metre in the geometry, `from`: the point of the file (metres) that became its origin. */
export function spinGlsl(file: string, { unit = 1, from = [0, 0, 0] }: { unit?: number; from?: readonly [number, number, number] } = {}): { key: string; normal: string; glsl: string } | undefined {
  const discs = PROPELLERS[file];
  if (!discs) return undefined;
  const lean = STANCE[file] ?? 0;
  /** GLSL that turns the vector `what` (from the hub, or a normal) of every vertex of one disc. */
  const disc = ({ at, r, rate }: Propeller, take: string, give: string): string => `{
  vec3 mwP = position / ${f(unit)} + ${vec(from)} - ${vec(at)};
  ${tip('mwP', -lean)}
  if (mwP.x > -0.006 && mwP.x < ${f(r * DISC_DEEP)} && dot(mwP.yz, mwP.yz) < ${f((r * 1.006) ** 2)}) {
    float mwA = mod(uMwTime * ${f(rate)}, 6.2831853), mwC = cos(mwA), mwS = sin(mwA);
    vec3 mwV = ${take};
    ${tip('mwV', -lean)}
    mwV.yz = mat2(mwC, mwS, -mwS, mwC) * mwV.yz;
    ${tip('mwV', lean)}
    ${give};
  }
}`;
  return {
    key: `spin-${file}-${f(unit)}`,
    normal: discs.map((d) => disc(d, 'objectNormal', 'objectNormal = mwV')).join('\n'),
    glsl: discs
      .map((d) => {
        const hub = vec(d.at.map((x, i) => (x - from[i]!) * unit));
        return disc(d, `transformed - ${hub}`, `transformed = ${hub} + mwV`);
      })
      .join('\n'),
  };
}
