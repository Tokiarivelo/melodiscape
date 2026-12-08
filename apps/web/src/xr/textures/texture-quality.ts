/**
 * Texture filtering per render tier (15-render-quality task 4.1a, requirement 9). `high` samples surface textures with
 * anisotropy 4, `low` with 1 (plain trilinear, the light path). Every shared texture registers here once; a tier change
 * updates them all. Three.js clamps the value to the GPU maximum at upload. View state, never part of the world state.
 */
import type { Texture } from 'three';
import { qualityStore, type QualityStore, type RenderQuality } from '../quality-tier';

/** Anisotropy of each tier (`docs/rendering-upgrade-plan.md` phase 4). */
export const ANISOTROPY: Readonly<Record<RenderQuality, number>> = { high: 4, low: 1 };

/** Anisotropy for a tier (pure). */
export function anisotropyFor(quality: RenderQuality): number {
  return ANISOTROPY[quality];
}

/** Shared textures that follow the tier. Textures live as long as the page caches them, so a plain set is enough. */
export class TextureQuality {
  private readonly textures = new Set<Texture>();
  private unsubscribe: (() => void) | null = null;

  constructor(private readonly store: QualityStore = qualityStore) {}

  /** Sets the tier's anisotropy on a texture and keeps it in step with later tier changes. Returns the texture. */
  track<T extends Texture>(texture: T): T {
    texture.anisotropy = anisotropyFor(this.store.quality);
    this.textures.add(texture);
    this.unsubscribe ??= this.store.subscribe(({ quality }) => this.apply(quality));
    return texture;
  }

  /** Stops following a texture (call before disposing it). */
  untrack(texture: Texture): void {
    this.textures.delete(texture);
  }

  get size(): number {
    return this.textures.size;
  }

  private apply(quality: RenderQuality): void {
    const value = anisotropyFor(quality);
    for (const texture of this.textures) {
      if (texture.anisotropy === value) continue;
      texture.anisotropy = value;
      // Filtering is set at upload: a loaded texture uploads again once, on this rare tier change.
      if (texture.image) texture.needsUpdate = true;
    }
  }
}

/** The page's registry, shared by every view. */
export const textureQuality = new TextureQuality();
