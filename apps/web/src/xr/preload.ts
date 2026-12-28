import { isLowEndDevice } from './perf-tier';
import type { MODELS } from './shapes/model-catalog';

/** Forged objects (`forge_<id>`) are made in code or served from `/forge`, never from `/models`. */
const FORGE_PREFIX = 'forge_';

/**
 * Warm-up done while the user is still on a library page, so "play" does not start from a black canvas: the JS of the
 * world (three, IWSDK, systems, the canvas chunk) and the authored GLB files are fetched ahead, in idle time.
 * Nothing here creates a World, touches WebGL or starts a clock: it only fills module and HTTP caches.
 */

interface Hints {
  readonly connection?: { readonly saveData?: boolean; readonly type?: string; readonly effectiveType?: string };
  readonly userAgent?: string;
  readonly maxTouchPoints?: number;
  readonly hardwareConcurrency?: number;
  readonly deviceMemory?: number;
}

const HANDHELD = /Android|iPhone|iPad|iPod|Mobile|Quest|OculusBrowser|Pico/i;

/** False when the user asked to save data: nothing is fetched ahead then. */
export function canPreload(hints: Hints = typeof navigator === 'undefined' ? {} : (navigator as Hints)): boolean {
  return hints.connection?.saveData !== true;
}

/**
 * The whole model catalog is about 200 MB: fetched ahead only on a computer with a good connection. A phone, a tablet, a
 * headset, a small machine or a mobile network gets the models of a world when it opens that world, and no others.
 */
export function canPreloadModels(hints: Hints = typeof navigator === 'undefined' ? {} : (navigator as Hints)): boolean {
  const { connection, userAgent = '', maxTouchPoints = 0 } = hints;
  const tablet = /Macintosh/.test(userAgent) && maxTouchPoints > 1; // an iPad says it is a Mac
  if (HANDHELD.test(userAgent) || tablet || isLowEndDevice(hints)) return false;
  if (connection?.type === 'cellular' || (connection?.effectiveType ?? '4g') !== '4g') return false;
  return canPreload(hints);
}

/** Every distinct GLB file name of the model catalog in `/models`. */
export function modelFiles(models: typeof MODELS): string[] {
  return [...new Set(Object.values(models).map((spec) => spec.file))].filter((file) => !file.startsWith(FORGE_PREFIX));
}

/** Runs `task` when the browser is idle (a short timeout where `requestIdleCallback` does not exist). */
function whenIdle(task: () => void): void {
  const w = globalThis as { requestIdleCallback?: (cb: () => void, opts?: { timeout: number }) => number };
  if (w.requestIdleCallback) w.requestIdleCallback(task, { timeout: 4000 });
  else setTimeout(task, 1500); // arch-allow: timer — idle fallback for fetching ahead, no world or clock involved
}

let runtimeStarted = false;

/** Fetches the 3D runtime chunks (the same dynamic imports `world-host` makes), once. */
export function preloadRuntime(): void {
  if (runtimeStarted || !canPreload()) return;
  runtimeStarted = true;
  whenIdle(() => {
    void import('three');
    void import('@iwsdk/core');
    void import('./systems/world-systems');
    void import('./systems/xr-systems');
    void import('./systems/xr-panel-system');
    void import('./systems/navigation-system');
    void import('@/features/world-view/components/WorldCanvas');
  });
}

let modelsStarted = false;

/**
 * Fetches the GLB files one by one (the browser HTTP cache then serves them when the world builds), each in its own idle
 * slice so a small machine is never blocked. Files are not parsed here.
 */
export function preloadModels(files?: readonly string[], base = '/models'): void {
  if (modelsStarted || !canPreloadModels()) return;
  modelsStarted = true;
  const queue: string[] = files ? [...files] : [];
  const next = (): void => {
    const file = queue.shift();
    if (!file) return;
    fetch(`${base}/${file}.glb`, { priority: 'low' } as RequestInit)
      .then((r) => r.arrayBuffer())
      .catch(() => undefined)
      .finally(() => whenIdle(next));
  };
  // The catalog imports three.js: read it in idle time too, so the first load of a library page stays light.
  if (files) whenIdle(next);
  else
    whenIdle(() => {
      void import('./shapes/model-catalog').then(({ MODELS: catalog }) => {
        queue.push(...modelFiles(catalog));
        next();
      });
    });
}
