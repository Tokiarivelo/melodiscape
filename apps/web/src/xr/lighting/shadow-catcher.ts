/**
 * Shadow catchers (15-render-quality task 4.1c, requirement 6). The ground of the worlds is unlit (vertex colours, so the
 * default look never drifts), and an unlit material shows no shadow. A catcher is a copy of the ground mesh with a
 * `ShadowMaterial`: it draws only the sun's shadow, by multiplying the unchanged ground colours: the light that is left is the one
 * of the sky (`GROUND_SHADE`), so a shadow is blue at noon and violet in the evening, and never a grey veil. It is
 * visible only while the sun casts shadows (`high`, outside XR: `SunShadow` shows and hides it), so `low` and the
 * headset keep the light path and no extra draw call. One catcher per ground mesh, never per note (requirement 9).
 */
import { AddEquation, Color, CustomBlending, Mesh, OneFactor, ShadowMaterial, SrcColorFactor, ZeroFactor, type BufferGeometry, type IUniform, type Object3D } from 'three';
import { templateHasCity } from '@/engine/city';
import { templateKeepsPlate } from '@/engine/town';
import type { WorldTemplate } from '@/engine/types';
import { GROUND_SHADE } from '../shapes/open-ground';
import { AIR } from './air';
import { installAirFog } from './air-fog';
import { LOOK } from './look';

/** Darkness of a full shadow on the ground (0 none, 1 black), where the hour does not say it. */
export const SHADOW_CATCHER_OPACITY = 0.35;
/** `userData` flag `SunShadow` looks for. */
export const SHADOW_CATCHER_FLAG = 'mwShadowCatcher';

/**
 * Worlds whose ground catches shadows: polished worlds, and towns and cities off the plate (same rule as the photographic
 * sky in `weather-view.ts`). The default plate world (Neon Nocturne, reference image) keeps its look. Pure.
 */
export function groundCatchesShadows(template: WorldTemplate): boolean {
  return template.fx.material === 'polished' || (templateHasCity(template) && !templateKeepsPlate(template));
}

export function isShadowCatcher(object: Object3D): boolean {
  return object.userData[SHADOW_CATCHER_FLAG] === true;
}

export interface ShadowCatcherOptions {
  /** Same reveal radius as the ground it covers (plate metres, mesh frame): no shadow beyond the revealed city. */
  readonly reveal?: IUniform<number>;
  readonly opacity?: number;
}

/** A far shadow fades in the air, as the ground does. */
const FAR = /* glsl */ `
#ifdef USE_FOG
#ifdef FOG_EXP2
gl_FragColor.rgb = mix(gl_FragColor.rgb, vec3(1.0), 1.0 - exp(-fogDensity * fogDensity * vFogDepth * vFogDepth));
#else
gl_FragColor.rgb = mix(gl_FragColor.rgb, vec3(1.0), uMwAir[0].w > 0.5 ? mwFarShare(vMwFar) : smoothstep(fogNear, fogFar, vFogDepth));
#endif
#endif`;

/** What a full shadow leaves of the colours of the screen: the light of `GROUND_SHADE`, developed. */
const veil = { value: new Color() };
function syncVeil(opacity: number): void {
  if (!LOOK.shadow || !AIR.open) veil.value.setRGB(1 - opacity, 1 - opacity, 1 - opacity);
  else {
    const { r, g, b } = GROUND_SHADE.value;
    veil.value.setRGB(r ** (1 / 2.2), g ** (1 / 2.2), b ** (1 / 2.2));
  }
}

/** A hidden catcher over `geometry` (shared, not owned: dispose the returned material only). */
export function shadowCatcher(geometry: BufferGeometry, options: ShadowCatcherOptions = {}): Mesh<BufferGeometry, ShadowMaterial> {
  const material = new ShadowMaterial({
    opacity: options.opacity ?? SHADOW_CATCHER_OPACITY,
    depthWrite: false,
    // Drawn over the ground it copies: pulled towards the camera so it never fights with it.
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1,
    // The picture times the colour drawn here.
    blending: CustomBlending,
    blendEquation: AddEquation,
    blendSrc: ZeroFactor,
    blendDst: SrcColorFactor,
    blendSrcAlpha: ZeroFactor,
    blendDstAlpha: OneFactor,
  });
  installAirFog(); // the share of the air, `mwFarShare`
  const reveal = options.reveal;
  material.onBeforeCompile = (shader) => {
    shader.uniforms.uVeil = veil;
    shader.fragmentShader = shader.fragmentShader
      .replace('void main() {', 'uniform vec3 uVeil;\nvoid main() {')
      .replace(/gl_FragColor\s*=[^;]*;/, 'gl_FragColor = vec4(mix(uVeil, vec3(1.0), getShadowMask()), 1.0);')
      .replace('#include <tonemapping_fragment>', '')
      .replace('#include <colorspace_fragment>', '')
      .replace('#include <fog_fragment>', FAR);
    if (!reveal) return;
    shader.uniforms.uReveal = reveal;
    shader.vertexShader =
      'varying vec2 vMwPlate;\n' + shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvMwPlate = transformed.xz;');
    shader.fragmentShader =
      'uniform float uReveal;\nvarying vec2 vMwPlate;\n' +
      shader.fragmentShader.replace('void main() {', 'void main() {\n\tif (length(vMwPlate) > uReveal) discard;');
  };
  material.customProgramCacheKey = () => `mw-shadow-catcher-v2${reveal ? '-reveal' : ''}`;
  const mesh = new Mesh(geometry, material);
  mesh.name = 'shadow-catcher';
  mesh.userData[SHADOW_CATCHER_FLAG] = true;
  mesh.visible = false;
  mesh.castShadow = false;
  mesh.receiveShadow = true;
  mesh.frustumCulled = false;
  mesh.renderOrder = 1; // after the opaque ground, before the glow
  mesh.onBeforeRender = () => syncVeil(material.opacity);
  return mesh;
}
