/**
 * Paint stage of a sculpt object (spec 18 task 2.2): the authored model takes over from the carved field and its
 * colours rise from the base, stroke by stroke, over the clay. The vertex colour also says what a surface is (the
 * contract of `scripts/blender/build_forge_figurines.py`): light unsaturated greys are metal, bright saturated colours
 * glow once the lights are on (task 2.3), everything else is cloth or leather.
 */
import { Color, MeshStandardMaterial, Vector2 } from 'three';
import { SPRAY_TURNS } from './spray-can';

/** Sway amplitude of capes, hair and tails at rest and during the encore (model units, about 1 = the figure's height). */
export const SWAY_IDLE = 0.004;
export const SWAY_ENCORE = 0.03;

/** Width of the paint front, as a share of the model height. */
export const PAINT_EDGE = 0.08;

export interface PaintUniforms {
  uPaint: { value: number };
  uGlow: { value: number };
  uMinY: { value: number };
  uHeight: { value: number };
  uClay: { value: Color };
  /** Spray sweep 0–1.2 (see `sweepOf`): where the can has been, so a point stays painted once the can has passed. */
  uSweep: { value: number };
  /** Centre of the model on the ground plane (x, z), the axis the can circles round. */
  uCenter: { value: Vector2 };
  /** Seconds (the audio clock) and amplitude of the sway of loose cloth and hair (`_sway` vertex weights, model units). */
  uSwayT: { value: number };
  uSwayAmp: { value: number };
}

/** The paint front height (0 base, 1 top, beyond the edge when done) for a paint progress 0–1. */
export function paintFront(progress: number): number {
  return -PAINT_EDGE + progress * (1 + 2 * PAINT_EDGE);
}

export function createPaintMaterial(minY: number, height: number, clay: Color, center: Vector2 = new Vector2()): { material: MeshStandardMaterial; uniforms: PaintUniforms } {
  const uniforms: PaintUniforms = {
    uPaint: { value: paintFront(0) },
    uGlow: { value: 0 },
    uMinY: { value: minY },
    uHeight: { value: height },
    uClay: { value: clay.clone() },
    uSweep: { value: 0 },
    uCenter: { value: center.clone() },
    uSwayT: { value: 0 },
    uSwayAmp: { value: SWAY_IDLE },
  };
  const material = new MeshStandardMaterial({ vertexColors: true, roughness: 0.8, metalness: 0 });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying float vForgeH;\nvarying vec3 vForgeP;\nuniform float uMinY;\nuniform float uHeight;\nuniform float uSwayT;\nuniform float uSwayAmp;\nattribute float _sway;')
      .replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
float forgePhase = uSwayT * 2.2 + position.y * 7.0 + position.x * 5.0;
vec3 forgeGust = vec3(sin(forgePhase) * 0.6 + sin(uSwayT * 0.9 + position.y * 3.0) * 0.4, -abs(sin(forgePhase * 0.5)) * 0.12, cos(forgePhase * 0.8 + 1.3));
transformed += forgeGust * (_sway * _sway) * uSwayAmp;
vForgeH = (position.y - uMinY) / uHeight;
vForgeP = position;`,
      );
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
varying float vForgeH;
varying vec3 vForgeP;
uniform float uPaint;
uniform float uSweep;
uniform vec2 uCenter;
uniform float uGlow;
uniform vec3 uClay;
float forgeHash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }`,
      )
      .replace(
        '#include <color_fragment>',
        `#include <color_fragment>
float forgeSat = max(max(diffuseColor.r, diffuseColor.g), diffuseColor.b) - min(min(diffuseColor.r, diffuseColor.g), diffuseColor.b);
float forgeLum = dot(diffuseColor.rgb, vec3(0.299, 0.587, 0.114));
float forgeMetal = step(forgeSat, 0.12) * step(0.3, forgeLum);
float forgeGlowMask = step(0.45, forgeSat) * step(0.5, forgeLum);
float forgeEdge = (forgeHash(floor(vForgeP * 60.0)) - 0.5) * ${PAINT_EDGE.toFixed(3)};
float forgeAngle = atan(vForgeP.z - uCenter.y, vForgeP.x - uCenter.x) / 6.2831853 + 0.5;
float forgeLast = min(uSweep - fract(${SPRAY_TURNS.toFixed(1)} * uSweep - forgeAngle) / ${SPRAY_TURNS.toFixed(1)}, 1.0);
float forgeFront = ${(-PAINT_EDGE).toFixed(3)} + max(forgeLast, 0.0) * ${(1 + 2 * PAINT_EDGE).toFixed(3)};
float forgePainted = uSweep <= 0.0 ? 0.0 : smoothstep(forgeFront + 0.012, forgeFront - 0.012, vForgeH + forgeEdge);
vec3 forgeFinal = diffuseColor.rgb;
diffuseColor.rgb = mix(uClay, forgeFinal, forgePainted);`,
      )
      .replace(
        '#include <roughnessmap_fragment>',
        '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.32, forgeMetal * forgePainted);',
      )
      .replace(
        '#include <metalnessmap_fragment>',
        '#include <metalnessmap_fragment>\nmetalnessFactor = mix(metalnessFactor, 0.85, forgeMetal * forgePainted);',
      )
      .replace(
        '#include <emissivemap_fragment>',
        '#include <emissivemap_fragment>\ntotalEmissiveRadiance += forgeFinal * forgeGlowMask * forgePainted * uGlow * 1.6;',
      );
  };
  material.customProgramCacheKey = () => 'forge-paint-v3';
  return { material, uniforms };
}
