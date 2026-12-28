/**
 * The real composer of the `post` render path (15-render-quality task 3.2), built from three's own post-processing
 * examples (MIT, shipped with three: no new dependency). Order: scene (tone mapped per material, as on screen) → clamp
 * (NaN/Inf) → bloom on values above 1 → SMAA → vignette. The scene has a target of its own: with several samples a pixel
 * where the machine has the time (`smooth-edges.ts`), a joint of a car or a wire is a fine line and not a row of dots; the passes after it need one.
 *
 * Tone mapping: an `OutputPass` would tone-map every pixel, including materials with `toneMapped = false` (sky, glow,
 * staff), and greyed Living City. three applies the per-material tone mapping and sRGB output only for the screen or an
 * XR render target, so the composer's targets are flagged `isXRRenderTarget`: the scene pass then matches the direct
 * render exactly, and only the opted-out HDR glow exceeds 1, which is what the bloom picks up. No ambient occlusion: GTAO
 * blackened the additive glow (staff, notes) and the whole of Living City (design.md § Post-process as built). A world under an
 * open sky takes the clamp and the vignette of `lens.ts` instead (contact, shafts, grade); the others are unchanged. Needs WebGL: covered by the browser checks, the wrapper logic by `render-path.test.ts`.
 */
import { DepthTexture, HalfFloatType, SRGBColorSpace, UnsignedIntType, Vector2, WebGLRenderTarget, type Camera, type PerspectiveCamera, type Scene, type WebGLRenderer } from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { Pass } from 'three/examples/jsm/postprocessing/Pass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { SMAAPass } from 'three/examples/jsm/postprocessing/SMAAPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { VignetteShader } from 'three/examples/jsm/shaders/VignetteShader.js';
import { AIR } from '../lighting/air';
import { LOOK } from '../lighting/look';
import { WorldLens } from './lens';
import type { ComposerLike } from './render-path';
import { SmoothEdges } from './smooth-edges';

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

/** Samples a pixel of the scene. */
export const SCENE_SAMPLES = 4;

export function createComposer(renderer: WebGLRenderer, scene: Scene, camera: Camera): ComposerLike {
  const samples = Math.min(SCENE_SAMPLES, renderer.capabilities.maxSamples);
  const edges = new SmoothEdges();
  let last = Number.NaN;
  const picture = new WebGLRenderTarget(1, 1, { type: HalfFloatType, depthTexture: new DepthTexture(1, 1, UnsignedIntType) });
  const target = new WebGLRenderTarget(1, 1, { type: HalfFloatType, depthBuffer: false });
  const composer = new EffectComposer(renderer, target);
  const scenePass = new (class extends Pass {
    override needsSwap = false;
    override render(): void {
      renderer.setRenderTarget(picture);
      renderer.render(scene, camera);
    }
  })();
  const bloom = new UnrealBloomPass(new Vector2(1, 1), 0, BLOOM_RADIUS, BLOOM_THRESHOLD);
  const smaa = new SMAAPass();
  const vignette = new ShaderPass(VignetteShader);
  const { offset, darkness } = vignette.uniforms;
  if (offset) offset.value = VIGNETTE_OFFSET;
  if (darkness) darkness.value = VIGNETTE_DARKNESS;
  composer.addPass(scenePass);
  const clamp = new ShaderPass(ClampShader, 'picture'); // no uniform of that name: it reads the scene, not the pass before
  clamp.uniforms.tDiffuse!.value = picture.texture;
  const lens = new WorldLens(camera as PerspectiveCamera, picture, HDR_CLAMP);
  composer.addPass(clamp);
  composer.addPass(lens.touch);
  composer.addPass(bloom);
  composer.addPass(smaa);
  composer.addPass(vignette);
  composer.addPass(lens.develop);
  const flagTargets = (): void => {
    for (const rt of [picture, composer.renderTarget1, composer.renderTarget2]) {
      (rt as { isXRRenderTarget?: boolean }).isXRRenderTarget = true;
      rt.texture.colorSpace = SRGBColorSpace; // the scene pass writes display-ready (sRGB) values, as for the screen
    }
  };
  flagTargets();
  return {
    render() {
      const now = performance.now();
      const smooth = edges.frame(now - last) || LOOK.edges === 'always';
      last = now;
      const wanted = LOOK.edges && smooth ? samples : 0;
      if (picture.samples !== wanted) {
        picture.samples = wanted;
        picture.dispose();
      }
      const open = AIR.open;
      const film = open && (LOOK.grade || LOOK.shafts);
      clamp.enabled = !open;
      lens.touch.enabled = open;
      vignette.enabled = !film;
      lens.develop.enabled = film;
      composer.render();
    },
    setSize(width, height, pixelRatio) {
      composer.setPixelRatio(pixelRatio);
      composer.setSize(width, height);
      picture.setSize(Math.max(1, Math.floor(width * pixelRatio)), Math.max(1, Math.floor(height * pixelRatio)));
      lens.setSize(width * pixelRatio, height * pixelRatio);
      flagTargets();
    },
    setBloom(strength) {
      bloom.strength = strength * BLOOM_PER_FX;
      bloom.enabled = bloom.strength > 0;
    },
    dispose() {
      for (const pass of composer.passes) pass.dispose();
      lens.dispose();
      composer.dispose();
      picture.dispose();
      target.dispose();
    },
  };
}
