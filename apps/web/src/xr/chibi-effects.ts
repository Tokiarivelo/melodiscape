/**
 * The powers of an animated chibi: draws the effect meshes of its GLB (skill `chibi-animate`, `motion/fx.py`) as light and
 * matter, and turns their marks into lamps for the stage. Everything follows from the move and its time: `show(move, t)`
 * twice gives the same picture.
 */
import {
  Color,
  DoubleSide,
  FrontSide,
  Mesh,
  NormalBlending,
  PointLight,
  ShaderMaterial,
  Vector2,
  type AnimationClip,
  type IUniform,
  type MeshStandardMaterial,
  type Object3D,
  type BufferAttribute,
  type InterleavedBufferAttribute,
} from 'three';
import { stoneMaterial } from './chibi-stone';

/** Effects of a move are separate meshes named `fx_...`: they do not count in the figure's size or triangles. */
export const EFFECT = /^fx_/;
/** The renderer pays for every lamp on every pixel: this many are shown, the strongest. */
export const MAX_LAMPS = 3;
/** Intensity of a lamp of strength 1, for a figure one unit high. */
const LAMP_CANDELA = 1.5;
const LAMP_REACH = 4;

/** `[time, value, ...]` rows, times rising. */
export type Track = readonly (readonly number[])[];

interface Lamp {
  color: Color;
  keys: Track;
}

export interface Marks {
  fade: ReadonlyMap<string, Track>;
  draw: ReadonlyMap<string, Track>;
  lamps: Lamp[];
  dark: Track;
}

/** Rows of numbers from a file's extras; empty when one of them is malformed or out of order. */
export function trackOf(value: unknown, width: number): Track {
  if (!Array.isArray(value)) return [];
  const rows = value.filter((row): row is number[] => Array.isArray(row) && row.length === width && row.every((n) => Number.isFinite(n)));
  return rows.length === value.length && rows.every((row, i) => i === 0 || row[0]! >= rows[i - 1]![0]!) ? rows : [];
}

function tracks(value: unknown, width: number): Map<string, Track> {
  if (typeof value !== 'object' || value === null) return new Map();
  return new Map(
    Object.entries(value)
      .map(([name, rows]) => [name, trackOf(rows, width)] as const)
      .filter(([, rows]) => rows.length > 0),
  );
}

/** A clip's marks; the extras are data from a file: what is malformed is left out. */
export function readMarks(clip: AnimationClip): Marks {
  const extras = clip.userData as Record<string, unknown>;
  const lamps: Lamp[] = [];
  for (const raw of Array.isArray(extras.lights) ? (extras.lights as Record<string, unknown>[]) : []) {
    const keys = trackOf(raw?.keys, 5);
    const rgb = trackOf([[0, ...(Array.isArray(raw?.color) ? (raw.color as number[]) : [])]], 4)[0] as [number, number, number, number] | undefined;
    if (keys.length > 0 && rgb) lamps.push({ color: new Color(rgb[1], rgb[2], rgb[3]), keys });
  }
  return { fade: tracks(extras.fade, 2), draw: tracks(extras.draw, 3), lamps, dark: trackOf(extras.dark, 2) };
}

/** Value `column` of a track at time `t`: straight between two rows, still before the first and after the last. */
export function valueAt(rows: Track, t: number, column = 1): number {
  const last = rows.length - 1;
  if (last < 0) return 0;
  if (t <= rows[0]![0]!) return rows[0]![column]!;
  if (t >= rows[last]![0]!) return rows[last]![column]!;
  const i = rows.findIndex((row) => row[0]! > t);
  const a = rows[i - 1]!;
  const b = rows[i]!;
  return a[column]! + ((b[column]! - a[column]!) * (t - a[0]!)) / (b[0]! - a[0]!);
}

/** `POOLED`: every effect of the figure in one mesh, a bone for each, its fade and its span read in a table by the number of the bone (`fight/fight-effects.ts`). */
export const EFFECT_VERTEX = /* glsl */ `
#include <skinning_pars_vertex>
attribute vec4 color;
attribute vec4 _look;
attribute vec4 _flow;
#ifdef POOLED
uniform highp sampler2D uMarks;
// Where the bones of this mesh begin in the table, and the length its packed places are counted in.
uniform float uFirst;
uniform float uUnit;
varying vec3 vMark;
#define uSpan vMark.yz
#else
uniform vec2 uSpan;
#define uUnit 1.0
#endif
// The floor in the scene, and how far the figure was let down on it.
uniform vec2 uFloor;
varying vec4 vColor;
varying vec4 vLook;
varying vec4 vFlow;
varying vec3 vNormalV;
varying vec3 vView;
void main() {
  vColor = color;
  vLook = _look;
  vFlow = _flow;
#ifdef POOLED
  vMark = texelFetch(uMarks, ivec2(int(skinIndex.x + uFirst), 0), 0).xyz;
  if (vMark.x < 0.003) {
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    return;
  }
#endif
  vec3 at = position;
  if (_look.w > 0.75 && _look.y > 0.5 && _look.x > 0.0) {
    // A long body seen through a moving window: _look.x is four times its distance to the middle line. Thin at the tail, full at two thirds, a slimmer neck.
    float s = clamp((_flow.x - uSpan.x) / max(uSpan.y - uSpan.x, 1e-3), 0.0, 1.0);
    float k = (0.26 + 0.74 * smoothstep(0.0, 0.55, s)) * (1.0 - 0.30 * smoothstep(0.72, 0.96, s));
    at -= normal * _look.x * 0.25 * (1.0 - k) / uUnit;
  }
  vec3 transformed = at;
  vec3 objectNormal = normal;
#ifdef POOLED
  mat4 bone = getBoneMatrix(skinIndex.x);
  #ifdef JOINTED
  // A cat has bones of its own.
  bone = bone * skinWeight.x + getBoneMatrix(skinIndex.y) * skinWeight.y + getBoneMatrix(skinIndex.z) * skinWeight.z + getBoneMatrix(skinIndex.w) * skinWeight.w;
  #endif
  bone = bindMatrixInverse * bone * bindMatrix;
  transformed = (bone * vec4(at, 1.0)).xyz;
  objectNormal = mat3(bone) * (normal / max(vec3(dot(bone[0].xyz, bone[0].xyz), dot(bone[1].xyz, bone[1].xyz), dot(bone[2].xyz, bone[2].xyz)), vec3(1e-8)));
#else
  // A cat has bones of its own.
  #include <skinbase_vertex>
  #include <skinnormal_vertex>
  #include <skinning_vertex>
#endif
  vec4 w = modelMatrix * vec4(transformed, 1.0);
  // What was drawn on the floor or a little over it does not go under it with the figure.
  if (uFloor.y > 0.0 && _look.w < 0.75 && w.y < uFloor.x && w.y + uFloor.y > -0.2 * uFloor.y) w.y = uFloor.x;
  vec4 p = viewMatrix * w;
  // Normals of a mesh stretched along one axis: divide by the scale twice, no inverse to go wrong when an axis is flat.
  vec3 s = vec3(dot(modelMatrix[0].xyz, modelMatrix[0].xyz), dot(modelMatrix[1].xyz, modelMatrix[1].xyz), dot(modelMatrix[2].xyz, modelMatrix[2].xyz));
  vNormalV = mat3(modelViewMatrix) * (objectNormal / max(s, vec3(1e-8)));
  vView = -p.xyz;
  gl_Position = projectionMatrix * p;
  // The black line of a body with bones stands a little behind it: ink round it, none in its folds.
  if (_flow.z < -0.5) {
    #ifdef POOLED
    float tall = length(bone[0].xyz) / uUnit;
    #else
    float tall = length(objectNormal);
    #endif
    vec4 back = projectionMatrix * vec4(p.xy, p.z - 0.02 * tall, 1.0);
    gl_Position.z = back.z * gl_Position.w / back.w;
  }
}`;

/**
 * Premultiplied output: light adds to the picture (alpha 0), matter hides what is behind it.
 * `_look`: soft, hot, rim, cover. `_flow`: along, across, noise amount, noise speed (drawn bodies: rows of scales).
 */
export const EFFECT_FRAGMENT = /* glsl */ `
#ifdef POOLED
varying vec3 vMark;
#define uFade vMark.x
#define uSpan vMark.yz
#else
uniform float uFade;
uniform vec2 uSpan;
#endif
uniform float uTime;
uniform float uFilm;
varying vec4 vColor;
varying vec4 vLook;
varying vec4 vFlow;
varying vec3 vNormalV;
varying vec3 vView;

float hash(vec2 p) {
  vec3 q = fract(vec3(p.xyx) * 0.1031);
  q += dot(q, q.yzx + 33.33);
  return fract((q.x + q.y) * q.z);
}
float noise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

/**
 * Scales that overlap, as they are inked: x along (one a row), y round (one a scale), the free edge towards the tail. Returns (ink on the edge, light on the lip, a tone of its own).
 */
vec3 scales(vec2 p) {
  vec3 found = vec3(0.0);
  for (int k = 0; k < 3; k++) {
    float row = floor(p.x) + 1.0 - float(k);
    float shift = mod(row, 2.0) * 0.5;
    float col = floor(p.y + shift);
    vec2 d = vec2(row + 1.0 - p.x, (p.y + shift - col - 0.5) * 1.55);
    float r = length(d) / 1.18;
    if (r < 1.0) {
      found = vec3(smoothstep(0.84, 0.93, r), smoothstep(0.52, 0.80, r) * step(0.0, d.x), hash(vec2(row, col)));
      break;
    }
  }
  return found;
}

void main() {
  bool closed = vLook.w > 0.75;
  bool cel = closed && vLook.y > 0.5;
#ifdef LYING
  // Drawn in one go, both sides at once: the two gos of the full model count each side as the front one in its turn.
  bool front = true;
#else
  bool front = gl_FrontFacing;
#endif
  if (closed && !front) discard;
  float cover = step(0.25, vLook.w);
  vec3 n = normalize(vNormalV + vec3(0.0, 0.0, 1e-6));
  if (!front) n = -n;
  float facing = clamp(abs(dot(n, normalize(vView))), 0.0, 1.0);
  float outline = 1.0 - facing;

  float alpha = vColor.a * uFade;
  float soft = cel ? 0.0 : vLook.x * 16.0;
  if (soft > 0.05) alpha *= pow(max(facing, 1e-3), soft);
  alpha *= mix(1.0, 0.10 + 1.4 * outline * outline * outline, vLook.z * (1.0 - cover));
  if (cel) alpha *= step(uSpan.x, vFlow.x) * step(vFlow.x, uSpan.y);
  else alpha *= smoothstep(uSpan.x - 0.10, uSpan.x + 0.02, vFlow.x) * (1.0 - smoothstep(uSpan.y - 0.02, uSpan.y + 0.03, vFlow.x));

  vec2 at = vec2(vFlow.x * 7.0 - uTime * vFlow.w * 8.0, vFlow.y * 9.0);
  float grain = vFlow.z > 0.01 ? 0.62 * noise(at) + 0.38 * noise(at * 2.3 + 17.0) : 0.5;
  vec3 c = vColor.rgb;
  if (cover < 0.5) {
    alpha *= mix(1.0, 1.9 * smoothstep(0.18, 0.85, grain), vFlow.z);
    c = mix(c, vec3(1.0), vLook.y * pow(facing, 14.0) * uFade * uFade);
  } else if (soft > 0.05) {
    alpha *= mix(1.0, smoothstep(0.15, 0.75, grain) * 1.3, vFlow.z);
  } else if (cel) {
    // Drawn as in a Japanese animated film: two tones with a sharp edge between them, one hard highlight, a thin light behind. _flow.w: rows of scales in thousands.
    vec3 l = normalize(vec3(-0.45, 0.75, 0.55));
    float lit = dot(n, l);
    float rows = vFlow.w * 1000.0;
    if (rows > 1.0) {
      float belly = 1.0 - smoothstep(0.30, 0.33, vFlow.y);
      vec3 mark = scales(vec2(vFlow.x * rows, vFlow.y * 7.0));
      float far = smoothstep(0.9, 0.35, fwidth(vFlow.x * rows));
      lit += (mark.z - 0.5) * 0.30 * far;
      c = mix(c, c * 0.30, mark.x * 0.85 * far * (1.0 - belly));
      c = mix(c, min(c * 1.45 + 0.10, vec3(1.0)), mark.y * (1.0 - mark.x) * 0.55 * far * (1.0 - belly));
      float plate = fract(vFlow.x * rows * 0.55);
      c = mix(c, c * 0.45, smoothstep(0.80, 0.90, plate) * far * belly);
      c = mix(c, c * 0.30, (smoothstep(0.25, 0.30, vFlow.y) - smoothstep(0.33, 0.37, vFlow.y)) * far);
    }
    float edge = max(fwidth(lit), 0.01);
    vec3 shade = c * mix(vec3(0.42, 0.42, 0.58), vec3(0.62, 0.52, 0.60), smoothstep(0.1, 0.9, c.r - c.b + 0.4));
    // _flow.z: paint on a face (an eye), no shadow falls on it.
    c = mix(shade, c, max(smoothstep(0.02 - edge, 0.02 + edge, lit), step(0.5, vFlow.z)));
    if (rows < 1.0) c += vLook.z * 0.55 * smoothstep(0.93, 0.96, dot(n, normalize(l + vec3(0.0, 0.0, 1.0))));
    c += vLook.z * (vColor.rgb * 0.8 + 0.10) * smoothstep(0.70, 0.76, outline) * step(0.0, n.y + 0.35);
  } else {
    // Matter: a soft light from above, a wet highlight, its own light on the outline.
    vec3 l = normalize(vec3(-0.35, 0.85, 0.45));
    float lit = 0.5 + 0.5 * dot(n, l);
    c *= 0.42 + 0.72 * lit;
    if (closed) c *= 1.0 - 0.45 * vFlow.z * smoothstep(0.35, 0.75, noise(vec2(vFlow.y * 26.0, vFlow.x * 3.0)));
    else {
      // An open sheet of water: foam runs up its face, its lip breaks into fingers.
      c = mix(c, vec3(0.92, 0.98, 1.0), vFlow.z * smoothstep(0.52, 0.80, grain) * (0.15 + 0.65 * vFlow.x));
      alpha *= mix(1.0, smoothstep(0.32, 0.60, grain), smoothstep(0.62, 0.95, vFlow.x) * vFlow.z);
    }
    c += vLook.z * (vColor.rgb * 0.9 + 0.12) * pow(outline, 2.5);
    c += vLook.z * 0.5 * pow(max(dot(n, normalize(l + vec3(0.0, 0.0, 1.0))), 0.0), 40.0);
  }
  alpha = clamp(alpha, 0.0, 1.0);
  if (alpha < 0.003) discard;
  if (uFilm > 0.0 && cover < 0.5) {
    // Drawn as light: what was near white is far brighter than white, and a halo dies as fast as it does on a screen.
    float top = max(c.r, max(c.g, c.b));
    c *= 1.0 + 2.6 * uFilm * smoothstep(0.45, 1.0, top) * smoothstep(0.35, 0.95, alpha);
    alpha = pow(alpha, mix(1.0, 1.75, uFilm));
  }
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
  gl_FragColor = vec4(gl_FragColor.rgb * alpha, alpha * cover);
}`;

interface Effect {
  mesh: Mesh;
  material: ShaderMaterial | MeshStandardMaterial;
  fade: IUniform<number>;
  span: IUniform<Vector2>;
}

/** A mesh made of bodies drawn in two tones (`_look`: hot and cover both up). */
function isInked(look: BufferAttribute | InterleavedBufferAttribute): boolean {
  for (let i = 0; i < look.count; i += 97) if (look.getY(i) < 0.5 || look.getW(i) < 0.75) return false;
  return true;
}

/** Solid matter of the ground (`earth.py`): inked marks, and every point rooted. */
function isStone(look: BufferAttribute | InterleavedBufferAttribute, flow: BufferAttribute | InterleavedBufferAttribute): boolean {
  if (!isInked(look)) return false;
  for (let i = 0; i < flow.count; i += 97) if (flow.getW(i) > -0.25) return false;
  return true;
}

/** The lamps of the powers. Always the same number of them: one more would compile every material again in the middle of a power. */
export class PowerLamps {
  private readonly lamps: PointLight[] = [];

  constructor(
    private readonly root: Object3D,
    private readonly unit: number,
    count: number,
  ) {
    for (let i = 0; i < count; i++) {
      const lamp = new PointLight(0xffffff, 0, LAMP_REACH * unit, 2);
      this.lamps.push(lamp);
      root.add(lamp);
    }
  }

  /** The strongest lamps of a move at `t`; the others are out. */
  show(marks: Marks | undefined, t: number): void {
    const lit = (marks?.lamps ?? [])
      .filter((lamp) => t >= lamp.keys[0]![0]! && t <= lamp.keys[lamp.keys.length - 1]![0]!)
      .map((lamp) => ({ lamp, power: valueAt(lamp.keys, t, 4) }))
      .sort((a, b) => b.power - a.power);
    this.lamps.forEach((light, i) => {
      const one = lit[i];
      light.intensity = one ? one.power * LAMP_CANDELA * this.unit * this.unit : 0;
      if (!one) return;
      light.color.copy(one.lamp.color);
      light.position.set(valueAt(one.lamp.keys, t, 1), valueAt(one.lamp.keys, t, 2), valueAt(one.lamp.keys, t, 3));
    });
  }

  dispose(): void {
    for (const lamp of this.lamps) {
      this.root.remove(lamp);
      lamp.dispose();
    }
  }
}

export class ChibiEffects {
  private readonly marks: ReadonlyMap<string, Marks>;
  private readonly effects = new Map<string, Effect>();
  private readonly lamps: PowerLamps;
  private readonly time: IUniform<number> = { value: 0 };
  /** 1 when the picture is drawn in high dynamic range (the cinema mode). */
  readonly film: IUniform<number> = { value: 0 };
  private readonly floor: IUniform<Vector2> = { value: new Vector2() };
  /** False when the figure holds something else than its own lantern or staff: the glow of its guard belongs to that thing. */
  armed = true;

  /** `height`: of the figure, in its own units; the lamps' strength and reach follow it. `lit`: false for a figure whose powers light nothing (the opponent). */
  constructor(
    private readonly root: Object3D,
    clips: readonly AnimationClip[],
    height: number,
    lit = true,
  ) {
    this.marks = new Map(clips.map((clip) => [clip.name, readMarks(clip)]));
    root.traverse((node) => {
      const mesh = node as Mesh;
      if (!mesh.isMesh || !EFFECT.test(mesh.name)) return;
      mesh.visible = false;
      // A file written before the marks keeps its plain material.
      if (!mesh.geometry.attributes._look || !mesh.geometry.attributes._flow) return;
      const fade: IUniform<number> = { value: 1 };
      const span: IUniform<Vector2> = { value: new Vector2(-1, 2) };
      if (isStone(mesh.geometry.attributes._look, mesh.geometry.attributes._flow)) {
        const material = stoneMaterial(height, this.floor, fade);
        mesh.material = material;
        mesh.castShadow = mesh.receiveShadow = true;
        this.effects.set(mesh.name, { mesh, material, fade, span });
        return;
      }
      const inked = isInked(mesh.geometry.attributes._look);
      const material = new ShaderMaterial({
        uniforms: { uFade: fade, uSpan: span, uTime: this.time, uFilm: this.film, uFloor: this.floor },
        vertexShader: EFFECT_VERTEX,
        fragmentShader: EFFECT_FRAGMENT,
        // Inked bodies hide themselves and each other: their black line is a second skin seen from inside.
        side: inked ? FrontSide : DoubleSide,
        transparent: true,
        depthWrite: inked,
        blending: NormalBlending,
        premultipliedAlpha: true,
        // Water and shells: their far side first, their near side over it.
        forceSinglePass: false,
      });
      mesh.material = material;
      if (inked) mesh.renderOrder = -1;
      this.effects.set(mesh.name, { mesh, material, fade, span });
    });
    this.lamps = new PowerLamps(root, height, lit && [...this.marks.values()].some((m) => m.lamps.length > 0) ? MAX_LAMPS : 0);
  }

  /** The figure of this height has been let down by `drop` on a floor at 0. */
  stand(drop: number, height: number): void {
    this.floor.value.set(0.004 * height, drop);
  }

  /** Shows the effects of `move` at `t`; answers how far the studio goes down (0-1). */
  show(move: string | null, t: number): number {
    const marks = move === null || (move === 'idle' && !this.armed) ? undefined : this.marks.get(move);
    const mine = `fx_${move ?? ''}_`;
    this.time.value = t;
    this.root.traverse((node) => {
      if (!EFFECT.test(node.name) || !(node as Mesh).isMesh) return;
      const s = node.scale;
      const known = this.effects.get(node.name);
      let fade = 1;
      if (known && marks) {
        const rows = marks.fade.get(node.name);
        const span = marks.draw.get(node.name);
        fade = rows ? valueAt(rows, t) : 1;
        known.fade.value = fade;
        known.span.value.set(span ? valueAt(span, t, 1) : -1, span ? valueAt(span, t, 2) : 2);
      }
      node.visible = marks !== undefined && isOwn(node.name, mine) && Math.max(s.x, s.y, s.z) > 1e-4 && fade > 0.003;
    });
    this.lamps.show(marks, t);
    return marks ? Math.min(1, Math.max(0, valueAt(marks.dark, t))) : 0;
  }

  dispose(): void {
    for (const { material } of this.effects.values()) material.dispose();
    this.lamps.dispose();
    this.effects.clear();
  }
}

/** `fx_power_1_3` belongs to `power_1`: the move's name, then one number. */
function isOwn(name: string, prefix: string): boolean {
  return name.startsWith(prefix) && /^\d+$/.test(name.slice(prefix.length));
}
