/**
 * What the cinema mode of the chibi viewer lights the figure with, and how its materials answer: a photographer's studio (large soft panels
 * around a dark room), skin that lets a little red light through, cloth with a soft edge, wet eyes, hollows that stay dark.
 * The materials of the file stay what they are: they are given a few lines of shader while the mode is on, and give them back.
 */
import {
  BackSide,
  BoxGeometry,
  ClampToEdgeWrapping,
  Color,
  DataTexture,
  DataUtils,
  HalfFloatType,
  LinearFilter,
  LinearSRGBColorSpace,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  PlaneGeometry,
  RGBAFormat,
  Scene,
  Vector2,
  type IUniform,
  type Object3D,
  type SkinnedMesh,
  type Texture,
} from 'three';
import type { DetailMaps } from './chibi-cinema-detail';
import { NOT_MAKING } from './making/matter';

/** How a matter answers the light. */
export interface Matter {
  /** Light that goes through and comes out red, 0-1. */
  through: number;
  /** Fine hair of a cloth or a skin that catches the light on the outline, 0-1. */
  fuzz: number;
  /** Height of the weave, 0-1. */
  weave: number;
  /** What is taken off the reflection of the studio, 0-1: a painted eye must stay readable. */
  veil: number;
  /** Replaces the roughness of the file; null keeps it. */
  rough: number | null;
}

const PLAIN: Matter = { through: 0, fuzz: 0, weave: 0, veil: 0, rough: null };
/** By the first word of the material's name in the file; the first one that matches wins. */
const MATTERS: readonly (readonly [RegExp, Matter])[] = [
  [/eye|iris|cornea|lacquer/i, { through: 0, fuzz: 0, weave: 0, veil: 0.7, rough: 0.09 }],
  [/skin|lip|ear|face/i, { through: 1, fuzz: 0.16, weave: 0, veil: 0, rough: 0.5 }],
  [/cotton|cloth|knit|wool|yarn|fabric|felt|denim|linen|velvet|fur/i, { through: 0.12, fuzz: 0.45, weave: 1, veil: 0, rough: null }],
  [/silk|satin/i, { through: 0.05, fuzz: 0.2, weave: 0.25, veil: 0, rough: 0.42 }],
  [/hair|curl|lash|brow/i, { through: 0.12, fuzz: 0.12, weave: 0, veil: 0, rough: 0.4 }],
  [/leather|shoe|boot|rubber|paint|vinyl|resin/i, { through: 0.05, fuzz: 0.05, weave: 0, veil: 0, rough: 0.34 }],
];

export function matterOf(name: string): Matter {
  return MATTERS.find(([word]) => word.test(name))?.[1] ?? PLAIN;
}

/** Shared by every material on stage: one write a frame. */
export interface CinemaUniforms {
  uHollow: IUniform<Texture | null>;
  uFrame: IUniform<Vector2>;
  /** One pixel of the picture of hollows. */
  uHollowStep: IUniform<Vector2>;
  /** Threads of a weave in one unit of the scene. */
  uThread: IUniform<number>;
  /** Time of the song while a figure is made (`making/matter`): what is not there yet has no hollow. */
  uMaking: IUniform<number>;
}

export const cinemaUniforms = (): CinemaUniforms => ({ uHollow: { value: null }, uFrame: { value: new Vector2(1, 1) }, uHollowStep: { value: new Vector2(1, 1) }, uThread: { value: 1 }, uMaking: { value: NOT_MAKING } });

const HEAD = /* glsl */ `
uniform sampler2D uHollow;
uniform vec2 uFrame;
uniform vec2 uHollowStep;
uniform float uThread;
uniform vec4 uMatter;
varying vec3 vRest;
#ifdef CHIBI_DETAIL
uniform sampler2D uDetailNormal;
uniform sampler2D uDetailColour;
varying vec2 vDetail;
varying mat3 vTurn;
vec3 detail(sampler2D map) { return texture2D(map, vDetail).rgb * 2.007874 - 1.007874; }
#endif
float thread(vec3 p) {
  // Two families of threads that cross, one over the other in turn.
  vec2 q = vec2(p.x + p.z, p.y) * uThread;
  vec2 w = abs(sin(q * 3.14159265));
  float turn = step(0.5, fract((floor(q.x) + floor(q.y)) * 0.5));
  return mix(w.x * (0.6 + 0.4 * w.y), w.y * (0.6 + 0.4 * w.x), turn);
}
`;

/** The full model's colour, then its normal: both are differences, nought where there is nothing to add. */
const TONE = /* glsl */ `
#ifdef CHIBI_DETAIL
{
  vec3 tone = max(sqrt(diffuseColor.rgb) + detail(uDetailColour), vec3(0.0));
  diffuseColor.rgb = tone * tone;
}
#endif
`;

const BUMP = /* glsl */ `
#ifdef CHIBI_DETAIL
normal = normalize(normal + vTurn * detail(uDetailNormal) * faceDirection);
#endif
if (uMatter.z > 0.0) {
  // The weave fades out before it is finer than a pixel.
  vec2 fine = vec2(length(fwidth(vRest.xz)), fwidth(vRest.y)) * uThread;
  float seen = uMatter.z * smoothstep(0.40, 0.15, max(fine.x, fine.y));
  if (seen > 0.0) {
    float h = thread(vRest);
    vec3 px = dFdx(-vViewPosition), py = dFdy(-vViewPosition);
    vec3 r1 = cross(py, normal), r2 = cross(normal, px);
    float det = dot(px, r1);
    // Asked again one pixel further, not taken from the neighbour: no steps of two pixels.
    vec3 slope = sign(det) * ((thread(vRest + dFdx(vRest)) - h) * r1 + (thread(vRest + dFdy(vRest)) - h) * r2) * 0.16 / uThread;
    normal = normalize(abs(det) * normal - slope * seen);
    diffuseColor.rgb *= 1.0 - 0.07 * seen * (1.0 - h);
  }
}
`;

const REST = /* glsl */ `
#include <begin_vertex>
  vRest = position * uPacked;
#ifdef CHIBI_DETAIL
  vDetail = uv;
  vTurn = normalMatrix;
  #ifdef USE_SKINNING
    vTurn = normalMatrix * (mat3(skinMatrix) / max(length(skinMatrix[0].xyz), 1e-9));
  #endif
#endif
`;

const ANSWER = /* glsl */ `
{
  // On an outline the pixel of the hollows may belong to what is behind: the neighbour as far as this point is asked instead, or the outline sparkles.
  vec2 at = gl_FragCoord.xy / uFrame;
  vec2 told = texture2D(uHollow, at).rg;
  float gap = abs(told.g - vViewPosition.z);
  for (int i = 0; i < 8; i++) {
    vec2 to = texture2D(uHollow, at + uHollowStep * (i < 4 ? vec2(i == 0 ? 1 : i == 1 ? -1 : 0, i == 2 ? 1 : i == 3 ? -1 : 0) : vec2(i < 6 ? 1 : -1, i % 2 == 0 ? 1 : -1))).rg;
    float g = abs(to.g - vViewPosition.z);
    if (g < gap * 0.5) {
      gap = g;
      told = to;
    }
  }
  float open = told.r;
  vec3 own = diffuseColor.rgb;
  // Light that bounces in a coloured hollow keeps its colour: a hollow of skin is red, not grey.
  vec3 a = 2.0404 * own - 0.3324, b = -4.7951 * own + 0.6417, c = 2.7552 * own + 0.6903;
  vec3 soft = max(vec3(open), ((open * a + b) * open + c) * open);
  vec3 v = normalize(vViewPosition);
  float facing = saturate(dot(normal, v));
  reflectedLight.indirectDiffuse *= soft;
  reflectedLight.indirectSpecular *= saturate(pow(facing + open, exp2(-16.0 * material.roughness - 1.0)) - 1.0 + open);
  reflectedLight.directDiffuse *= mix(vec3(1.0), soft, 0.45);
  // A spark smaller than a pixel would glow like a lamp.
  reflectedLight.directSpecular = min(reflectedLight.directSpecular * mix(1.0, open, 0.8) * smoothstep(0.02, 0.30, facing), vec3(1.6));
  // Wet eyes keep a small window in them, not a grey veil over the iris.
  reflectedLight.indirectSpecular *= 1.0 - uMatter.w;
  #if NUM_DIR_LIGHTS > 0
    if (uMatter.x + uMatter.y > 0.0) {
      vec3 bleed = vec3(0.0), edge = vec3(0.0);
      float rim = pow(1.0 - facing, 3.0);
      for (int i = 0; i < NUM_DIR_LIGHTS; i++) {
        float d = dot(normal, directionalLights[i].direction);
        vec3 w = vec3(0.30, 0.13, 0.09);
        bleed += directionalLights[i].color * max(vec3(0.0), saturate((d + w) / ((1.0 + w) * (1.0 + w))) - saturate(d));
        edge += directionalLights[i].color * saturate(d * 0.6 + 0.4);
      }
      reflectedLight.directDiffuse += own * RECIPROCAL_PI * open * (bleed * uMatter.x + edge * rim * uMatter.y * 1.6);
    }
  #endif
}
`;

type Hook = MeshStandardMaterial['onBeforeCompile'];
interface Kept {
  hook: Hook;
  key: () => string;
  roughness: number;
}

/** The packed positions of a file times this are in its own units. */
function packing(mesh: Mesh): number {
  const bones = (mesh as SkinnedMesh).isSkinnedMesh ? (mesh as SkinnedMesh).skeleton.boneInverses[0] : undefined;
  return bones ? bones.elements[0]! : mesh.scale.x;
}

/** Puts the lines of the mode in the materials under a figure, and takes them out. */
export class CinemaMatter {
  private readonly kept = new Map<MeshStandardMaterial, Kept>();

  constructor(private readonly uniforms: CinemaUniforms) {}

  /** Every lit material under `root`, once; called again when a figure changes clothes. */
  adopt(root: Object3D): void {
    root.traverse((node) => {
      const mesh = node as Mesh;
      if (!mesh.isMesh) return;
      for (const material of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) {
        if (!(material as MeshStandardMaterial).isMeshStandardMaterial || this.kept.has(material as MeshStandardMaterial)) continue;
        this.give(material as MeshStandardMaterial, packing(mesh));
      }
    });
  }

  private give(material: MeshStandardMaterial, packed: number): void {
    this.kept.set(material, { hook: material.onBeforeCompile, key: material.customProgramCacheKey, roughness: material.roughness });
    const matter = matterOf(material.name);
    if (matter.rough !== null && material.metalness < 0.3) material.roughness = Math.min(material.roughness, matter.rough);
    const { hook, key } = this.kept.get(material)!;
    material.onBeforeCompile = (shader, renderer) => {
      // What the material already does to its shader stays.
      hook.call(material, shader, renderer);
      const { uHollow, uFrame, uHollowStep, uThread } = this.uniforms;
      Object.assign(shader.uniforms, { uHollow, uFrame, uHollowStep, uThread }, { uMatter: { value: [matter.through, matter.fuzz, matter.weave, matter.veil] }, uPacked: { value: packed } });
      const maps = material.userData.detail as DetailMaps | undefined;
      if (maps) Object.assign(shader.uniforms, { uDetailNormal: { value: maps.normal }, uDetailColour: { value: maps.colour } });
      // Where the point is on the figure at rest: the weave moves with the cloth.
      shader.vertexShader = `uniform float uPacked;\nvarying vec3 vRest;\n#ifdef CHIBI_DETAIL\nvarying vec2 vDetail;\nvarying mat3 vTurn;\n#endif\n${shader.vertexShader}`.replace('#include <begin_vertex>', REST);
      shader.fragmentShader = `${HEAD}${shader.fragmentShader}`
        .replace('#include <color_fragment>', `#include <color_fragment>\n${TONE}`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${BUMP}`)
        .replace('#include <aomap_fragment>', `#include <aomap_fragment>\n${ANSWER}`);
    };
    material.customProgramCacheKey = () => `chibi-cinema ${key.call(material)}`;
    material.needsUpdate = true;
  }

  /** A material that is gone. */
  forget(root: Object3D): void {
    root.traverse((node) => {
      const { material } = node as Mesh;
      for (const one of Array.isArray(material) ? material : [material]) this.kept.delete(one as MeshStandardMaterial);
    });
  }

  /** Gives every material back as the file made it. */
  release(): void {
    for (const [material, { hook, key, roughness }] of this.kept) {
      material.onBeforeCompile = hook;
      material.customProgramCacheKey = key;
      material.roughness = roughness;
      material.needsUpdate = true;
    }
    this.kept.clear();
  }
}

/** Panels of the studio: where, how large, their light and their tint. The figure stands in the middle and looks at +z. */
const PANELS: readonly { at: readonly [number, number, number]; size: readonly [number, number]; light: number; tint: number }[] = [
  // The large one, front left and high: the shape of every highlight.
  { at: [-4.2, 3.6, 4.2], size: [4.6, 4.2], light: 5.5, tint: 0xfff6ec },
  // A wide ceiling, soft.
  { at: [0, 6, 0.5], size: [6, 4], light: 2.4, tint: 0xffffff },
  // The dim side.
  { at: [5.4, 1.4, 3], size: [2.4, 5], light: 1.1, tint: 0xdfe8ff },
  // Two tall strips behind: the bright line on the outline.
  { at: [-4.6, 2.4, -4], size: [1.3, 6], light: 6, tint: 0xcfe0ff },
  { at: [4.6, 2.4, -4], size: [1.3, 6], light: 6, tint: 0xffeedd },
];

/** The studio seen from the figure, to be made into an environment. `walls`: their light, 1 for a dark room. */
export function cinemaStudio(lit = 1): Scene {
  const scene = new Scene();
  const walls = new Mesh(new BoxGeometry(16, 13, 16), new MeshBasicMaterial({ color: new Color(0.05, 0.053, 0.064).multiplyScalar(lit), side: BackSide }));
  walls.position.y = 2;
  scene.add(walls);
  for (const { at, size, light, tint } of PANELS) {
    const panel = new Mesh(new PlaneGeometry(...size), new MeshBasicMaterial({ color: new Color(tint).multiplyScalar(light) }));
    panel.position.set(...at);
    panel.lookAt(0, 0.6, 0);
    scene.add(panel);
  }
  return scene;
}

/** The room where a song makes something is a workshop with its lamps on, not the dark studio of a finished figure: how many times the light of that
 * studio its walls give, then the edges and the middle of the paper behind. */
export const WORKSHOP = { walls: 5, paper: [11, 4.2] } as const;

/** Paper behind the figure: a soft pool of light that dies towards the edges. `lit`: [edges, pool], how many times the light of a dark room. */
export function cinemaBackdrop(size = 96, [edge, middle]: readonly [number, number] = [1, 1]): DataTexture {
  const data = new Uint16Array(size * size * 4);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const r = Math.hypot((x / (size - 1) - 0.5) * 1.5, (y / (size - 1) - 0.5) * 1.35);
      const pool = Math.exp(-r * r * 5.5);
      const i = (y * size + x) * 4;
      data[i] = DataUtils.toHalfFloat(0.006 * edge + 0.052 * middle * pool);
      data[i + 1] = DataUtils.toHalfFloat(0.0068 * edge + 0.056 * middle * pool);
      data[i + 2] = DataUtils.toHalfFloat(0.0105 * edge + 0.074 * middle * pool);
      data[i + 3] = DataUtils.toHalfFloat(1);
    }
  }
  const texture = new DataTexture(data, size, size, RGBAFormat, HalfFloatType);
  texture.colorSpace = LinearSRGBColorSpace;
  texture.minFilter = texture.magFilter = LinearFilter;
  texture.wrapS = texture.wrapT = ClampToEdgeWrapping;
  texture.needsUpdate = true;
  return texture;
}
