import { afterEach, describe, expect, it, vi } from 'vitest';
import { CompressedTexture, NoColorSpace, RepeatWrapping, SRGBColorSpace, Texture } from 'three';
import { ktx2Enabled, loadSurfaceTexture, setSurfaceLoaders, surfaceTextureUrls } from './surface-texture';
import { anisotropyFor } from './texture-quality';
import { qualityStore } from '../quality-tier';

let restore: () => void = () => {};
afterEach(() => restore());

describe('surface textures (15-render-quality task 4.1b)', () => {
  it('names the KTX2 file next to its JPG fallback', () => {
    expect(surfaceTextureUrls('/textures/bark-detail')).toEqual({
      ktx2: '/textures/bark-detail.ktx2',
      jpg: '/textures/bark-detail.jpg',
    });
  });

  it('loads the JPG when KTX2 is not enabled (tests, before the renderer exists)', async () => {
    const jpg = vi.fn(async () => new Texture());
    restore = setSurfaceLoaders({ ktx2: null, jpg });
    expect(ktx2Enabled()).toBe(false);
    await loadSurfaceTexture('/ground/meadow', { srgb: true });
    expect(jpg).toHaveBeenCalledWith('/ground/meadow.jpg');
  });

  it('prefers KTX2 when enabled and never fetches the JPG then', async () => {
    const compressed = new CompressedTexture([], 512, 512);
    const ktx2 = vi.fn(async () => compressed);
    const jpg = vi.fn(async () => new Texture());
    restore = setSurfaceLoaders({ ktx2, jpg });
    const texture = await loadSurfaceTexture('/textures/rock-normal', { srgb: false });
    expect(texture).toBe(compressed);
    expect(ktx2).toHaveBeenCalledWith('/textures/rock-normal.ktx2');
    expect(jpg).not.toHaveBeenCalled();
  });

  it('falls back to the JPG when the KTX2 file or the transcoder fails', async () => {
    const fallback = new Texture();
    restore = setSurfaceLoaders({
      ktx2: async () => {
        throw new Error('404');
      },
      jpg: async () => fallback,
    });
    expect(await loadSurfaceTexture('/textures/paint-rough', { srgb: false })).toBe(fallback);
  });

  it('rejects only when the JPG fails too', async () => {
    const fail = async (): Promise<Texture> => {
      throw new Error('offline');
    };
    restore = setSurfaceLoaders({ ktx2: fail, jpg: fail });
    await expect(loadSurfaceTexture('/textures/bark-detail', { srgb: true })).rejects.toThrow('offline');
  });

  it('repeats, sets the colour space and follows the tier anisotropy whatever the format', async () => {
    restore = setSurfaceLoaders({ ktx2: async () => new CompressedTexture([], 4, 4), jpg: async () => new Texture() });
    const colour = await loadSurfaceTexture('/textures/bark-detail', { srgb: true });
    const data = await loadSurfaceTexture('/textures/bark-normal', { srgb: false });
    expect(colour.colorSpace).toBe(SRGBColorSpace);
    expect(data.colorSpace).toBe(NoColorSpace);
    for (const t of [colour, data]) {
      expect(t.wrapS).toBe(RepeatWrapping);
      expect(t.wrapT).toBe(RepeatWrapping);
      expect(t.anisotropy).toBe(anisotropyFor(qualityStore.quality));
    }
  });
});

describe('enableKtx2', () => {
  it('keeps the JPG path when the renderer cannot report its compressed formats', async () => {
    const { enableKtx2 } = await import('./surface-texture');
    restore = setSurfaceLoaders({ ktx2: null, jpg: async () => new Texture() });
    enableKtx2({} as never);
    expect(ktx2Enabled()).toBe(false);
  });
});
