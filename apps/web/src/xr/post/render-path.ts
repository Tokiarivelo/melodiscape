/**
 * Render path of the world (15-render-quality requirement 7): `post` runs the composer (bloom, anti-aliasing,
 * vignette), `direct` is the plain IWSDK render. The composer only runs in the `high` tier, with no XR
 * session presenting and effects not reduced; XR always keeps the direct path (headset budget, plan O4).
 *
 * IWSDK renders once per frame with `renderer.render(world.scene, world.camera)` to the screen (spike in design.md
 * § Post-process spike). `wrapRender` intercepts exactly that call and hands it to the composer, whose own render pass
 * calls the original method; every other call (XR, render targets, other scenes) goes straight through.
 */
import type { Camera, Object3D, WebGLRenderer } from 'three';
import type { RenderQuality } from '../quality-tier';

/** `rest`: the world is kept but nobody looks at it (`world-keepalive.ts`), nothing is drawn. */
export type RenderPath = 'direct' | 'post' | 'rest';

export interface RenderPathInput {
  readonly quality: RenderQuality;
  readonly inXr: boolean;
  readonly reducedEffects: boolean;
  readonly resting?: boolean;
}

/** `post` only in `high`, outside XR, effects not reduced. Pure. */
export function renderPath({ quality, inXr, reducedEffects, resting = false }: RenderPathInput): RenderPath {
  if (resting && !inXr) return 'rest';
  return quality === 'high' && !inXr && !reducedEffects ? 'post' : 'direct';
}

/**
 * Share of the template bloom kept by the post-process on `polished` worlds: half. Their photographic sky is clamped
 * to 1 (`weather-view.ts`), so it never crosses the bloom threshold; only the staff, lamps and neon glow (`toneMapped =
 * false`, above 1) get a halo, kept softer than on `flat` (neon, night) worlds where the glow is the point.
 */
export const POLISHED_BLOOM_SHARE = 0.5;

/** Post-process bloom of a template (`fx.bloom` 0–2, `fx.material`). Pure. */
export function postBloom(fx: { readonly bloom: number; readonly material?: string }): number {
  return fx.material === 'polished' ? fx.bloom * POLISHED_BLOOM_SHARE : fx.bloom;
}

/** The composer seen by the wrapper (the real one is built in `composer.ts`, which needs WebGL). */
export interface ComposerLike {
  render(): void;
  setSize(width: number, height: number, pixelRatio: number): void;
  setBloom(strength: number): void;
  dispose(): void;
}

type WrappableRenderer = Pick<WebGLRenderer, 'render' | 'getRenderTarget' | 'getPixelRatio'> & {
  getSize(target: { x: number; y: number; set(x: number, y: number): unknown }): unknown;
};

export interface PostProcess {
  /** Template glow (`fx.bloom`, 0–2): the bloom pass strength follows it. */
  setBloom(bloom: number): void;
  readonly active: boolean;
  dispose(): void;
}

export function wrapRender(
  renderer: WrappableRenderer,
  scene: Object3D,
  camera: Camera,
  path: () => RenderPath,
  createComposer: () => ComposerLike,
): PostProcess {
  const original = renderer.render;
  let composer: ComposerLike | null = null;
  let inside = false;
  let active = false;
  let bloom = 0.8;
  let width = 0;
  let height = 0;
  let ratio = 0;
  const size = { x: 0, y: 0, set(x: number, y: number) { this.x = x; this.y = y; return this; } };

  renderer.render = function render(this: unknown, s: Object3D, c: Camera): void {
    const world = s === scene && c === camera;
    const way = world && !inside && renderer.getRenderTarget() === null ? path() : 'direct';
    if (way === 'rest') return;
    if (way !== 'post') {
      if (world && !inside) active = false; // inside: the composer's own scene pass
      original.call(renderer, s, c);
      return;
    }
    composer ??= createComposer();
    renderer.getSize(size);
    const pr = renderer.getPixelRatio();
    if (size.x !== width || size.y !== height || pr !== ratio) {
      width = size.x;
      height = size.y;
      ratio = pr;
      composer.setSize(width, height, ratio);
      composer.setBloom(bloom);
    }
    inside = true;
    try {
      composer.render();
    } finally {
      inside = false;
    }
    active = true;
  } as WebGLRenderer['render'];

  return {
    setBloom(value) {
      bloom = Number.isFinite(value) ? Math.min(2, Math.max(0, value)) : 0.8;
      composer?.setBloom(bloom);
    },
    get active() {
      return active;
    },
    dispose() {
      renderer.render = original;
      composer?.dispose();
      composer = null;
      active = false;
    },
  };
}
