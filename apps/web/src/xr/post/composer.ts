/**
 * The real composer of the `post` render path (15-render-quality task 3.2), built from three's own post-processing
 * examples (MIT, shipped with three: no new dependency). Order: scene (tone mapped per material, as on screen) → clamp
 * (NaN/Inf) → bloom on values above 1 → SMAA → vignette.
 *
 * Tone mapping: an `OutputPass` would tone-map every pixel, including materials with `toneMapped = false` (sky, glow,
 * staff), and greyed Living City. three applies the per-material tone mapping and sRGB output only for the screen or an
 * XR render target, so the composer's targets are flagged `isXRRenderTarget`: the scene pass then matches the direct
 * render exactly, and only the opted-out HDR glow exceeds 1, which is what the bloom picks up. No ambient occlusion: GTAO
 * blackened the additive glow (staff, notes) and the whole of Living City (design.md § Post-process as built). Needs WebGL: covered by the browser checks, the wrapper logic by `render-path.test.ts`.
 */
import { HalfFloatType, SRGBColorSpace, Vector2, WebGLRenderTarget, type Camera, type Scene, type WebGLRenderer } from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { SMAAPass } from 'three/examples/jsm/postprocessing/SMAAPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { VignetteShader } from 'three/examples/jsm/shaders/VignetteShader.js';
import type { ComposerLike } from './render-path';

/** Bloom only on values above this linear level: the neon and glow, not the lit surfaces. */
export const BLOOM_THRESHOLD = 1.0;
export const BLOOM_RADIUS = 0.35;
/** Bloom pass strength per unit of the template `fx.bloom` (0.8 by default → 0.2): a halo, never a wash. */
export const BLOOM_PER_FX = 0.25;
/**
 * Largest linear value kept after the scene pass. A photographic sun can exceed the half-float range (Inf) or give NaN;
 * the bloom blur would spread it over the whole frame (Living City rendered black). The clamp pass removes both.
 */
export const HDR_CLAMP = 12;

const ClampShader = {
  uniforms: { tDiffuse: { value: null }, limit: { value: HDR_CLAMP } },
  vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float limit; varying vec2 vUv;
void main() {
  vec4 c = texture2D(tDiffuse, vUv);
  bvec3 bad = bvec3(isnan(c.r) || isinf(c.r), isnan(c.g) || isinf(c.g), isnan(c.b) || isinf(c.b));
  vec3 rgb = mix(clamp(c.rgb, 0.0, limit), vec3(limit), vec3(bad));
  gl_FragColor = vec4(rgb, isnan(c.a) ? 1.0 : c.a);
}`,
};

/** Vignette: the corners a fifth darker, like a good lens; the middle of the edges a tenth. */
export const VIGNETTE_OFFSET = 0.63;
export const VIGNETTE_DARKNESS = 1.0;

export function createComposer(renderer: WebGLRenderer, scene: Scene, camera: Camera): ComposerLike {
  const target = new WebGLRenderTarget(1, 1, { type: HalfFloatType });
  const composer = new EffectComposer(renderer, target);
  const bloom = new UnrealBloomPass(new Vector2(1, 1), 0, BLOOM_RADIUS, BLOOM_THRESHOLD);
  const smaa = new SMAAPass();
  const vignette = new ShaderPass(VignetteShader);
  const { offset, darkness } = vignette.uniforms;
  if (offset) offset.value = VIGNETTE_OFFSET;
  if (darkness) darkness.value = VIGNETTE_DARKNESS;
  composer.addPass(new RenderPass(scene, camera));
  composer.addPass(new ShaderPass(ClampShader));
  composer.addPass(bloom);
  composer.addPass(smaa);
  composer.addPass(vignette);
  const flagTargets = (): void => {
    for (const rt of [composer.renderTarget1, composer.renderTarget2]) {
      (rt as { isXRRenderTarget?: boolean }).isXRRenderTarget = true;
      rt.texture.colorSpace = SRGBColorSpace; // the scene pass writes display-ready (sRGB) values, as for the screen
    }
  };
  flagTargets();
  return {
    render: () => composer.render(),
    setSize(width, height, pixelRatio) {
      composer.setPixelRatio(pixelRatio);
      composer.setSize(width, height);
      flagTargets();
    },
    setBloom(strength) {
      bloom.strength = strength * BLOOM_PER_FX;
      bloom.enabled = bloom.strength > 0;
    },
    dispose() {
      for (const pass of composer.passes) pass.dispose();
      composer.dispose();
      target.dispose();
    },
  };
}
