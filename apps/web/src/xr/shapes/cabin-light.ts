/**
 * The light inside a vehicle, added to the matters (`matter-shading.ts`). No shadow map is fine enough for a cabin of two metres in a town
 * of a kilometre, so the sun is followed by hand: from the pixel to the wall of the cabin; through a window it goes on, through a post or the roof it
 * stops. The patches of sun slide over the floor and the seats when the vehicle turns. One ray against one box: a few operations.
 */
import { Color, ShaderChunk, Vector3, Vector4, type MeshStandardMaterial } from 'three';
import { MATTER } from './matter-shading';
import type { CabinSpec } from '../views/ride-cabins';

export interface CabinLight {
  /** Towards the sun, in the frame of the model. */
  readonly sun: { value: Vector3 };
  readonly sunColor: { value: Color };
  /** Strength of the lamps inside, colour included. */
  readonly glow: { value: Color };
  /** The burner: its place and its strength (0 = out). */
  readonly fire: { value: Vector4 };
}

export function cabinLight(spec: CabinSpec): CabinLight {
  return {
    sun: { value: new Vector3(0.4, 0.8, 0.4).normalize() },
    sunColor: { value: new Color(0, 0, 0) },
    glow: { value: new Color(0, 0, 0) },
    fire: { value: new Vector4(...(spec.fire ?? [0, 0, 0]), 0) },
  };
}

const f = (v: number): string => v.toFixed(4);
const v3 = (v: readonly number[]): string => `vec3(${v.map(f).join(', ')})`;

/** Call it after `addMatter`. */
export function addCabinLight(material: MeshStandardMaterial, spec: CabinSpec, light: CabinLight): void {
  const matter = material.onBeforeCompile;
  const key = material.customProgramCacheKey.bind(material);
  const { min, max, band, step, post, top, ends } = spec.room;
  material.onBeforeCompile = (shader, renderer) => {
    matter.call(material, shader, renderer);
    Object.assign(shader.uniforms, { uCabSun: light.sun, uCabSunColor: light.sunColor, uCabGlow: light.glow, uCabFire: light.fire });
    const head = `uniform vec3 uCabSun, uCabSunColor, uCabGlow;
uniform vec4 uCabFire;
const vec3 cabMin = ${v3(min)}, cabMax = ${v3(max)};
bool cabIn(vec3 p) { return all(greaterThan(p, cabMin)) && all(lessThan(p, cabMax)); }
// how much of the sun comes in to p: a window lets it through, its edge blurs with the distance
float cabSun(vec3 p) {
  if (!cabIn(p)) return 1.0;
  vec3 d = uCabSun + vec3(1e-5), t3 = (mix(cabMin, cabMax, step(vec3(0.0), d)) - p) / d;
  float t = min(t3.x, min(t3.y, t3.z));
  if (t == t3.y) return ${top ? 'step(0.0, d.y)' : '0.0'};
  vec3 q = p + d * t;
  float soft = 0.006 + 0.012 * t;
  float open = smoothstep(${f(band[0])} - soft, ${f(band[0])} + soft, q.y) * (1.0 - smoothstep(${f(band[1])} - soft, ${f(band[1])} + soft, q.y));
  if (t == t3.x) return open * ${ends ? '1.0' : `smoothstep(${f(band[0])} - soft, ${f(band[0])} + soft, q.y)`};
${step > 0 ? `  float bay = abs(fract(q.x / ${f(step)} + 0.5) - 0.5) * ${f(step)};
  open *= smoothstep(${f(post)} - soft, ${f(post)} + soft, bay);` : ''}
  return open;
}
`;
    const lights = ShaderChunk.lights_fragment_begin.replace(
      'getDirectionalLightInfo( directionalLight, directLight );',
      'getDirectionalLightInfo( directionalLight, directLight );\n\t\tdirectLight.color *= cabLit;',
    );
    shader.fragmentShader = shader.fragmentShader
      .replace('void main() {', `${head}void main() {`)
      .replace('#include <lights_fragment_begin>', `float cabLit = cabSun(vMwAt);\n${lights}`)
      .replace(
        '#include <lights_fragment_end>',
        `#include <lights_fragment_end>
  if (cabIn(vMwAt)) { reflectedLight.indirectDiffuse *= ${f(spec.shade)}; reflectedLight.indirectSpecular *= ${f(0.35 + 0.65 * spec.shade)}; }`,
      )
      .replace(
        '#include <emissivemap_fragment>',
        `#include <emissivemap_fragment>
  if (cabIn(vMwAt)) totalEmissiveRadiance += diffuseColor.rgb * uCabGlow * (0.45 + 0.55 * clamp(vMwFlat.y, 0.0, 1.0)) * mix(0.55, 1.0, clamp((vMwAt.y - cabMin.y) / (cabMax.y - cabMin.y), 0.0, 1.0));
${spec.thin !== undefined ? `  if (vMwAt.y > ${f(spec.thin)} && mwIs(${MATTER.cloth}.0)) { // the sun through thin cloth, and the fire that lights it from within
    float behind = max(dot(-normalize(vMwFlat), uCabSun), 0.0);
    totalEmissiveRadiance += diffuseColor.rgb * uCabSunColor * (0.16 + 0.55 * behind);
    totalEmissiveRadiance += diffuseColor.rgb * vec3(1.0, 0.52, 0.18) * uCabFire.w * 3.2 / (1.0 + 0.035 * dot(vMwAt - uCabFire.xyz, vMwAt - uCabFire.xyz));
  }` : ''}
${spec.fire ? `  { vec3 toFire = uCabFire.xyz - vMwAt; float far2 = dot(toFire, toFire); if (far2 < 16.0) totalEmissiveRadiance += diffuseColor.rgb * vec3(1.0, 0.55, 0.2) * uCabFire.w * 2.6 * max(dot(normalize(vMwFlat), normalize(toFire)), 0.0) / (0.35 + far2); }` : ''}`,
      );
  };
  material.customProgramCacheKey = () => `${key()}-cab-v1-${spec.file}`;
}
