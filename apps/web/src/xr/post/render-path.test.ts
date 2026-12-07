import fc from 'fast-check';
import { Object3D, PerspectiveCamera } from 'three';
import { describe, expect, it, vi } from 'vitest';
import { POLISHED_BLOOM_SHARE, postBloom, renderPath, wrapRender, type ComposerLike, type RenderPath } from './render-path';

describe('postBloom', () => {
  it('keeps the template bloom on flat worlds and none on polished ones', () => {
    expect(postBloom({ bloom: 0.8, material: 'flat' })).toBe(0.8);
    expect(postBloom({ bloom: 0.8, material: 'polished' })).toBe(0.8 * POLISHED_BLOOM_SHARE);
    expect(POLISHED_BLOOM_SHARE).toBeGreaterThan(0);
    expect(POLISHED_BLOOM_SHARE).toBeLessThan(1);
  });
});

describe('renderPath', () => {
  it('is post only in high, outside XR, effects not reduced', () => {
    fc.assert(
      fc.property(fc.constantFrom('high', 'low' as const), fc.boolean(), fc.boolean(), (quality, inXr, reducedEffects) => {
        const p = renderPath({ quality, inXr, reducedEffects });
        expect(p === 'post').toBe(quality === 'high' && !inXr && !reducedEffects);
      }),
    );
  });
});

function setup(initial: RenderPath) {
  let path = initial;
  const scene = new Object3D();
  const camera = new PerspectiveCamera();
  const original = vi.fn();
  const renderer = {
    render: original,
    target: null as unknown,
    getRenderTarget() {
      return this.target;
    },
    getPixelRatio: () => 2,
    getSize: (v: { set(x: number, y: number): unknown }) => v.set(800, 600),
  };
  const composer: ComposerLike = {
    render: vi.fn(() => renderer.render(scene, camera)), // the render pass goes back through the wrapper
    setSize: vi.fn(),
    setBloom: vi.fn(),
    dispose: vi.fn(),
  };
  const create = vi.fn(() => composer);
  const post = wrapRender(renderer as never, scene, camera, () => path, create);
  return { renderer, scene, camera, original, composer, create, post, setPath: (p: RenderPath) => (path = p) };
}

describe('wrapRender', () => {
  it('direct path: the original render, no composer built', () => {
    const { renderer, scene, camera, original, create, post } = setup('direct');
    renderer.render(scene, camera);
    expect(original).toHaveBeenCalledTimes(1);
    expect(create).not.toHaveBeenCalled();
    expect(post.active).toBe(false);
  });

  it('post path: the composer renders once, its scene pass reaches the original render, size follows', () => {
    const { renderer, scene, camera, original, composer, post } = setup('post');
    post.setBloom(1.2);
    renderer.render(scene, camera);
    expect(composer.render).toHaveBeenCalledTimes(1);
    expect(original).toHaveBeenCalledTimes(1);
    expect(composer.setSize).toHaveBeenCalledWith(800, 600, 2);
    expect(composer.setBloom).toHaveBeenCalledWith(1.2);
    expect(post.active).toBe(true);
  });

  it('other scenes, render targets and XR go straight through; leaving post restores the direct path', () => {
    const { renderer, scene, camera, original, composer, post, setPath } = setup('post');
    renderer.render(new Object3D(), camera);
    renderer.target = {};
    renderer.render(scene, camera);
    renderer.target = null;
    expect(composer.render).not.toHaveBeenCalled();
    renderer.render(scene, camera);
    setPath('direct'); // e.g. an XR session starts
    renderer.render(scene, camera);
    expect(post.active).toBe(false);
    expect(composer.render).toHaveBeenCalledTimes(1);
    expect(original).toHaveBeenCalledTimes(4);
  });

  it('dispose restores the original method and frees the composer', () => {
    const { renderer, scene, camera, original, composer, post } = setup('post');
    renderer.render(scene, camera);
    post.dispose();
    expect(renderer.render).toBe(original);
    expect(composer.dispose).toHaveBeenCalled();
  });

  it('clamps the template bloom', () => {
    const { renderer, scene, camera, composer, post } = setup('post');
    renderer.render(scene, camera);
    post.setBloom(9);
    post.setBloom(NaN);
    expect(composer.setBloom).toHaveBeenNthCalledWith(2, 2);
    expect(composer.setBloom).toHaveBeenNthCalledWith(3, 0.8);
  });
});

describe('three.js revision the composer was checked with', () => {
  // `composer.ts` flags its targets `isXRRenderTarget` so three keeps the per-material tone mapping (a three internal).
  // An upgrade can silently grey the `high` tier: rerun `scripts/render-diagnosis.mjs` (low vs high, default world and
  // Living City), compare, then bump this number.
  it('is the installed one', async () => {
    const { REVISION } = await import('three');
    const { COMPOSER_CHECKED_THREE_REVISION } = await import('./composer-revision');
    expect(REVISION).toBe(COMPOSER_CHECKED_THREE_REVISION);
  });
});
