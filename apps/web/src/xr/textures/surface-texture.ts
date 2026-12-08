/**
 * Surface textures (polished detail maps, ground tiles) in KTX2 with a JPG fallback (15-render-quality task 4.1b,
 * requirements 5 and 9). Each texture ships as `<stem>.ktx2` (Basis Universal, made by `scripts/encode-ktx2.mjs`) next to
 * `<stem>.jpg`. Once the page's renderer enables KTX2 (`enableKtx2`, transcoder served from `public/basis/`), the KTX2
 * file is tried first: it stays compressed on the GPU (ETC2 / ASTC / BC), so it costs about a quarter of the memory and
 * uploads without a decode. Without KTX2 (tests, a failed transcoder, a missing file) the JPG loads as before.
 * View state, never part of the world state.
 */
import { NoColorSpace, RepeatWrapping, SRGBColorSpace, TextureLoader, type Texture, type WebGLRenderer } from 'three';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { textureQuality } from './texture-quality';

/** Where `basis_transcoder.js` / `.wasm` are served (copied from basis_universal by `scripts/encode-ktx2.mjs`). */
export const BASIS_TRANSCODER_PATH = '/basis/';

export type LoadTexture = (url: string) => Promise<Texture>;

export interface SurfaceTextureOptions {
  /** Colour map (sRGB) or data map (normal, roughness: linear). */
  readonly srgb: boolean;
}

/** The two files of a texture stem (pure). */
export function surfaceTextureUrls(stem: string): { ktx2: string; jpg: string } {
  return { ktx2: `${stem}.ktx2`, jpg: `${stem}.jpg` };
}

let ktx2: KTX2Loader | null = null;
let loadKtx2: LoadTexture | null = null;
let loadJpg: LoadTexture = (url) => new TextureLoader().loadAsync(url);

/**
 * Lets surface textures load as KTX2 (detects the GPU's compressed formats). Once per page: the loader and its transcoder
 * workers live as long as the page's texture caches; a later world keeps them (same GPU).
 */
export function enableKtx2(renderer: Pick<WebGLRenderer, 'extensions'>): void {
  if (ktx2) return;
  let loader: KTX2Loader;
  try {
    loader = new KTX2Loader().setTranscoderPath(BASIS_TRANSCODER_PATH).detectSupport(renderer as WebGLRenderer); // WebGL: reads only `extensions`
  } catch {
    return; // no usable WebGL context to detect formats on: JPG only, never a broken world
  }
  ktx2 = loader;
  loadKtx2 = (url) => loader.loadAsync(url);
}

/** Test seam: replace the two loaders (`null` KTX2 = not enabled). Returns a restore function. */
export function setSurfaceLoaders(loaders: { ktx2: LoadTexture | null; jpg: LoadTexture }): () => void {
  const before = { ktx2: loadKtx2, jpg: loadJpg };
  loadKtx2 = loaders.ktx2;
  loadJpg = loaders.jpg;
  return () => {
    loadKtx2 = before.ktx2;
    loadJpg = before.jpg;
  };
}

/** Whether the KTX2 path is on (the renderer enabled it). */
export function ktx2Enabled(): boolean {
  return loadKtx2 !== null;
}

/**
 * Loads a repeating surface texture: KTX2 when enabled, else (or when it fails) the JPG. The texture repeats, carries
 * the given colour space and follows the tier's anisotropy. Rejects only when the JPG fails too.
 */
export async function loadSurfaceTexture(stem: string, options: SurfaceTextureOptions): Promise<Texture> {
  const urls = surfaceTextureUrls(stem);
  let texture: Texture | null = null;
  if (loadKtx2) {
    try {
      texture = await loadKtx2(urls.ktx2);
    } catch {
      texture = null; // older build, missing file or transcoder error: the JPG is always there
    }
  }
  texture ??= await loadJpg(urls.jpg);
  texture.wrapS = texture.wrapT = RepeatWrapping;
  texture.colorSpace = options.srgb ? SRGBColorSpace : NoColorSpace;
  return textureQuality.track(texture);
}
