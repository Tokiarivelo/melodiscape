/**
 * The ribbon behind a striking limb: what a drawing would show as one stretched picture. Its way is baked with the clip (`trail` in its extras: `motion/fight/moves.py`), so the same moment gives the same
 * ribbon and no bone is asked twice. One mesh a fighter, made once.
 */
import { AdditiveBlending, BufferAttribute, BufferGeometry, Color, DoubleSide, DynamicDrawUsage, Mesh, ShaderMaterial } from 'three';

/** `[seconds, near x y z, far x y z]`, in the figure's own frame. */
type Row = readonly [number, number, number, number, number, number, number];
export interface Trail {
  readonly colour: readonly [number, number, number];
  /** Seconds of way seen behind the limb, and how long the end takes to go out. */
  readonly keep: number;
  readonly late: number;
  readonly rows: readonly Row[];
}
const PIECES = 24;
const numbers = (row: unknown, many: number): boolean => Array.isArray(row) && row.length === many && row.every((n) => Number.isFinite(n));

export function trailsOf(extras: Readonly<Record<string, unknown>>): Trail[] {
  const told = extras.trail;
  if (!Array.isArray(told)) return [];
  return told.filter((one): one is Trail => numbers(one?.colour, 3) && one.keep > 0 && one.late > 0 && Array.isArray(one.rows) && one.rows.length > 1 && one.rows.every((row: unknown) => numbers(row, 7)));
}

/** The part of a trail that is seen at `t`: from which second to which, and how strong; null when there is none. */
export function seenAt({ rows, keep, late }: Trail, t: number): { from: number; to: number; strength: number } | null {
  const [begins, ends] = [rows[0]![0], rows.at(-1)![0]];
  if (t <= begins || t >= ends + late) return null;
  return { from: Math.max(begins, t - keep), to: Math.min(t, ends), strength: t <= ends ? 1 : 1 - (t - ends) / late };
}

const VERTEX = /* glsl */ `
attribute vec2 along;
varying vec2 vAlong;
void main() {
  vAlong = along;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;
/** Thick in front, thin behind; its outer edge is the brightest. */
const FRAGMENT = /* glsl */ `
uniform vec3 colour;
uniform float strength;
varying vec2 vAlong;
void main() {
  float inner = 1.0 - vAlong.x;
  float body = smoothstep(inner, inner + 0.75 * vAlong.x + 0.01, vAlong.y) * (1.0 - smoothstep(0.78, 1.0, vAlong.y));
  float strands = 0.8 + 0.2 * sin(vAlong.y * 21.0 + 3.0 * vAlong.x);
  float light = body * strands * vAlong.x * (1.0 - smoothstep(0.86, 1.0, vAlong.x)) * strength;
  gl_FragColor = vec4(mix(colour, vec3(1.0), 0.6 * light) * light * 1.5, 1.0);
}`;

export class FightTrail {
  readonly mesh: Mesh<BufferGeometry, ShaderMaterial>;
  private readonly places = new BufferAttribute(new Float32Array(6 * (PIECES + 1)), 3).setUsage(DynamicDrawUsage);

  constructor() {
    const geometry = new BufferGeometry();
    const along = new Float32Array(4 * (PIECES + 1));
    for (let i = 0; i <= PIECES; i++) along.set([i / PIECES, 0, i / PIECES, 1], 4 * i);
    const index = Array.from({ length: PIECES }, (_, i) => [2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 1, 2 * i + 3, 2 * i + 2]).flat();
    geometry.setAttribute('position', this.places).setAttribute('along', new BufferAttribute(along, 2)).setIndex(index);
    const uniforms = { colour: { value: new Color() }, strength: { value: 0 } };
    this.mesh = new Mesh(geometry, new ShaderMaterial({ uniforms, vertexShader: VERTEX, fragmentShader: FRAGMENT, transparent: true, depthWrite: false, side: DoubleSide, blending: AdditiveBlending, toneMapped: false }));
    this.mesh.name = 'fight_trail';
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 10;
    this.mesh.visible = false;
  }

  show(trails: readonly Trail[], t: number): void {
    const trail = trails.find((one) => seenAt(one, t));
    this.mesh.visible = trail !== undefined;
    if (!trail) return;
    const { from, to, strength } = seenAt(trail, t)!;
    const { rows } = trail;
    const pace = (rows.length - 1) / (rows.at(-1)![0] - rows[0]![0]);
    for (let i = 0; i <= PIECES; i++) {
      const at = (from + ((to - from) * i) / PIECES - rows[0]![0]) * pace;
      const k = Math.min(rows.length - 2, Math.max(0, Math.floor(at)));
      const [a, b] = [rows[k]!, rows[k + 1]!];
      for (let n = 0; n < 6; n++) this.places.array[6 * i + n] = a[n + 1]! + (b[n + 1]! - a[n + 1]!) * (at - k);
    }
    this.places.needsUpdate = true;
    this.mesh.material.uniforms.colour!.value.setRGB(...trail.colour);
    this.mesh.material.uniforms.strength!.value = strength;
  }

  dispose(): void {
    this.mesh.removeFromParent();
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
  }
}
