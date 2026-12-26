/** The matters of a clock: metals turned on a lathe, blued screws, rubies. Colours are what the metal reflects, in linear light. */
import { Color, MeshStandardMaterial, type MeshStandardMaterialParameters } from 'three';

export type MetalName = 'brass' | 'rose' | 'steel' | 'blued' | 'plate' | 'dark' | 'ruby' | 'glass' | 'wood';

const LOOKS: Readonly<Record<MetalName, MeshStandardMaterialParameters & { grain: number }>> = {
  brass: { color: new Color(0.88, 0.58, 0.25), metalness: 1, roughness: 0.27, grain: 1 },
  rose: { color: new Color(0.86, 0.47, 0.32), metalness: 1, roughness: 0.25, grain: 1 },
  steel: { color: new Color(0.62, 0.64, 0.68), metalness: 1, roughness: 0.22, grain: 0.7 },
  blued: { color: new Color(0.03, 0.065, 0.2), metalness: 1, roughness: 0.18, grain: 0.3 },
  plate: { color: new Color(0.1, 0.108, 0.13), metalness: 1, roughness: 0.4, grain: 2 },
  dark: { color: new Color(0.022, 0.024, 0.03), metalness: 0.8, roughness: 0.42, grain: 0 },
  ruby: { color: new Color(0.55, 0.004, 0.03), metalness: 0, roughness: 0.05, emissive: new Color(0.24, 0.0, 0.012), grain: 0 },
  glass: { color: new Color(0.02, 0.025, 0.03), metalness: 0, roughness: 0.03, transparent: true, opacity: 0.18, grain: 0 },
  wood: { color: new Color(0.23, 0.085, 0.03), metalness: 0, roughness: 0.38, grain: 0 },
};

/**
 * Fine marks of the lathe round the axis of each piece (grain 1), or the pearls of a plate, small discs polished one over the other (grain 2).
 * The marks fade out before they are finer than a pixel.
 */
const MARKS = /* glsl */ `
if (uGrain > 0.0) {
  vec3 tilt = vec3(0.0);
  if (uGrain > 1.5) {
    float cell = 0.052;
    vec2 best = vec2(0.0); float top = -1.0;
    vec2 at = vTurned.xz / cell; vec2 base = floor(at);
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
      vec2 id = base + vec2(float(i), float(j));
      vec2 mid = id + 0.5 + vec2(0.5 * mod(id.y, 2.0) - 0.25, 0.0);
      vec2 d = at - mid;
      float order = id.x + 40.0 * id.y;
      if (dot(d, d) < 0.62 && order > top + (top < -0.5 ? -1e6 : 0.0)) { top = order + 1e5; best = d; }
    }
    float r = length(best);
    float seen = smoothstep(0.35, 0.08, fwidth(r)) ;
    vec2 way = best / max(r, 1e-3);
    tilt = vec3(way.x, 0.0, way.y) * (0.055 + 0.05 * sin(r * 90.0) * smoothstep(0.02, 0.004, fwidth(r))) * seen;
  } else {
    float r = length(vTurned.xz);
    float k = r * 420.0;
    float seen = smoothstep(0.9, 0.2, fwidth(k)) * smoothstep(0.6, 0.95, abs(vUp.y));
    float ring = fract(sin(floor(k) * 12.9898) * 437.5453) - 0.5;
    tilt = vec3(vTurned.x, 0.0, vTurned.z) / max(r, 1e-4) * ring * 0.16 * seen;
  }
  normal = normalize(normal + normalMatrixF * tilt);
}
`;

export function metal(name: MetalName): MeshStandardMaterial {
  const { grain, ...look } = LOOKS[name];
  const material = new MeshStandardMaterial(look);
  material.name = `clock_${name}`;
  // A lamp seen in a flat plate is a white sheet: the wheels live on what the room sends, the lamps only add their sparks.
  const calmLamps = (shader: { fragmentShader: string }): void => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n  reflectedLight.directSpecular *= 0.2;\n  reflectedLight.indirectSpecular /= 1.0 + 0.75 * max(reflectedLight.indirectSpecular.r, max(reflectedLight.indirectSpecular.g, reflectedLight.indirectSpecular.b));');
  };
  if (grain === 0) {
    material.onBeforeCompile = calmLamps;
    material.customProgramCacheKey = () => 'clock-plain';
  } else {
    material.onBeforeCompile = (shader) => {
      calmLamps(shader);
      shader.uniforms.uGrain = { value: grain > 1 ? 2 : 1 };
      shader.vertexShader = `varying vec3 vTurned;\nvarying vec3 vUp;\n${shader.vertexShader}`.replace('#include <begin_vertex>', '#include <begin_vertex>\n  vTurned = position;\n  vUp = normal;');
      shader.fragmentShader = `uniform float uGrain;\nuniform mat3 normalMatrix;\nvarying vec3 vTurned;\nvarying vec3 vUp;\n${shader.fragmentShader}`.replace(
        '#include <normal_fragment_maps>',
        `#include <normal_fragment_maps>\n${MARKS.replace('normalMatrixF', 'normalMatrix')}`,
      );
    };
    material.customProgramCacheKey = () => 'clock-metal';
  }
  return material;
}
