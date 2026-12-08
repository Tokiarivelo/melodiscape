/**
 * Shadow catchers (15-render-quality task 4.1c, requirement 6). The ground of the worlds is unlit (vertex colours, so the
 * default look never drifts), and an unlit material shows no shadow. A catcher is a copy of the ground mesh with a
 * `ShadowMaterial`: it draws only the sun's shadow, as a translucent dark layer, over the unchanged ground colours. It is
 * visible only while the sun casts shadows (`high`, outside XR: `SunShadow` shows and hides it), so `low` and the
 * headset keep the light path and no extra draw call. One catcher per ground mesh, never per note (requirement 9).
 */
import { Mesh, ShadowMaterial, type BufferGeometry, type IUniform, type Object3D } from 'three';
import { templateHasCity } from '@/engine/city';
import { templateKeepsPlate } from '@/engine/town';
import type { WorldTemplate } from '@/engine/types';

/** Darkness of a full shadow on the ground (0 none, 1 black). */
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

/** A hidden catcher over `geometry` (shared, not owned: dispose the returned material only). */
export function shadowCatcher(geometry: BufferGeometry, options: ShadowCatcherOptions = {}): Mesh<BufferGeometry, ShadowMaterial> {
  const material = new ShadowMaterial({
    opacity: options.opacity ?? SHADOW_CATCHER_OPACITY,
    depthWrite: false,
    // Drawn over the ground it copies: pulled towards the camera so it never fights with it.
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1,
  });
  const reveal = options.reveal;
  if (reveal) {
    material.onBeforeCompile = (shader) => {
      shader.uniforms.uReveal = reveal;
      shader.vertexShader =
        'varying vec2 vMwPlate;\n' + shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvMwPlate = transformed.xz;');
      shader.fragmentShader =
        'uniform float uReveal;\nvarying vec2 vMwPlate;\n' +
        shader.fragmentShader.replace('void main() {', 'void main() {\n\tif (length(vMwPlate) > uReveal) discard;');
    };
    material.customProgramCacheKey = () => 'mw-shadow-catcher-reveal-v1';
  }
  const mesh = new Mesh(geometry, material);
  mesh.name = 'shadow-catcher';
  mesh.userData[SHADOW_CATCHER_FLAG] = true;
  mesh.visible = false;
  mesh.castShadow = false;
  mesh.receiveShadow = true;
  mesh.frustumCulled = false;
  mesh.renderOrder = 1; // after the opaque ground, before the glow
  return mesh;
}
