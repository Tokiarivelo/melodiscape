/**
 * One image-based lighting source for the whole world (15-render-quality requirement 5): the night-sky HDR shared by the
 * polished materials (`envMap`) and `scene.environment` (every other PBR material). If the HDR cannot be loaded, a small
 * procedural gradient sky stands in, so a network error never leaves the world without reflections. Both textures are
 * page singletons (like the shapes' shared materials): never disposed per world. three.js prefilters an equirectangular
 * environment once (PMREM) when a material first uses it.
 */
import { Color, DataTexture, EquirectangularReflectionMapping, FloatType, LinearSRGBColorSpace, RGBAFormat, type Texture } from 'three';

/** Fallback sky: zenith, horizon and ground colours (linear values, a dim night like the HDR). */
export const FALLBACK_ZENITH = '#1b2350';
export const FALLBACK_HORIZON = '#5a4a8c';
export const FALLBACK_GROUND = '#120f24';
/** Size of the fallback equirectangular texture: tiny, PMREM blurs it anyway. */
export const FALLBACK_WIDTH = 64;
export const FALLBACK_HEIGHT = 32;

/** Colour of the fallback sky at a vertical position `v` (0 = straight down, 1 = straight up). */
export function fallbackSkyColor(v: number): Color {
  const t = Math.min(1, Math.max(0, Number.isFinite(v) ? v : 0.5));
  const ground = new Color(FALLBACK_GROUND);
  const horizon = new Color(FALLBACK_HORIZON);
  const zenith = new Color(FALLBACK_ZENITH);
  // Sharp-ish horizon band, softer towards the zenith.
  return t < 0.5 ? ground.lerp(horizon, Math.pow(t / 0.5, 3)) : horizon.lerp(zenith, Math.sqrt((t - 0.5) / 0.5));
}

let fallback: DataTexture | null = null;

/** The procedural fallback environment (equirectangular, cached for the page). */
export function fallbackEnvironment(): DataTexture {
  if (fallback) return fallback;
  const data = new Float32Array(FALLBACK_WIDTH * FALLBACK_HEIGHT * 4);
  for (let y = 0; y < FALLBACK_HEIGHT; y++) {
    const c = fallbackSkyColor(y / (FALLBACK_HEIGHT - 1));
    for (let x = 0; x < FALLBACK_WIDTH; x++) {
      const i = (y * FALLBACK_WIDTH + x) * 4;
      data[i] = c.r;
      data[i + 1] = c.g;
      data[i + 2] = c.b;
      data[i + 3] = 1;
    }
  }
  const texture = new DataTexture(data, FALLBACK_WIDTH, FALLBACK_HEIGHT, RGBAFormat, FloatType);
  texture.mapping = EquirectangularReflectionMapping;
  texture.colorSpace = LinearSRGBColorSpace;
  texture.flipY = false; // row 0 = bottom (ground)
  texture.name = 'mw-fallback-sky';
  texture.needsUpdate = true;
  fallback = texture;
  return texture;
}

/** The loaded environment, or the fallback when loading fails or yields nothing. Never rejects. */
export async function withFallback(load: () => Promise<Texture | null>): Promise<Texture> {
  try {
    return (await load()) ?? fallbackEnvironment();
  } catch {
    return fallbackEnvironment();
  }
}

/** Test helper: forget the cached fallback. */
export function resetEnvironmentForTests(): void {
  fallback = null;
}
