/**
 * Low tier mesher of the forge (spec 18 task 1.5, decision 008): remeshes the carved field in a worker when the pass
 * progress changes, at most `MAX_REMESH_PER_SEC` times a second, keeping only the latest request while one runs.
 * Without a Worker (tests, old browsers) it meshes on the calling thread.
 */
import type { ForgeField } from '../../engine/forge/field';
import { LOW_TIER_STRIDE, meshCarved } from '../../engine/forge/mesh-carved';
import type { NetMesh } from '../../engine/forge/surface-nets';

export const MAX_REMESH_PER_SEC = 10;
/** Progress changes smaller than this do not remesh. */
export const PROGRESS_EPSILON = 1e-3;

export type MesherRequest =
  | { readonly type: 'field'; readonly field: ForgeField }
  | { readonly type: 'mesh'; readonly id: number; readonly rough: number; readonly fine: number; readonly stride: number };

export type MesherResult = NetMesh & { readonly id: number };

export interface Mesher {
  /** Asks for the mesh at these progress values; `onMesh` gets it when ready. `now` is in ms. */
  request(rough: number, fine: number, now: number): void;
  dispose(): void;
}

export function createMesher(field: ForgeField, onMesh: (mesh: NetMesh) => void, stride = LOW_TIER_STRIDE): Mesher {
  let worker: Worker | null = null;
  try {
    worker = new Worker(new URL('./surface-nets.worker.ts', import.meta.url), { type: 'module' });
    worker.postMessage({ type: 'field', field } satisfies MesherRequest);
  } catch {
    worker = null;
  }
  let busy = false;
  let lastSent = -Infinity;
  let sent: [number, number] = [-1, -1];
  let pending: [number, number] | null = null;
  let id = 0;

  const send = (rough: number, fine: number, now: number): void => {
    sent = [rough, fine];
    lastSent = now;
    if (!worker) {
      onMesh(meshCarved(field, rough, fine, stride));
      return;
    }
    busy = true;
    id += 1;
    worker.postMessage({ type: 'mesh', id, rough, fine, stride } satisfies MesherRequest);
  };

  if (worker) {
    worker.onmessage = (event: MessageEvent<MesherResult>) => {
      busy = false;
      if (event.data.id === id) onMesh(event.data);
      if (pending) {
        const [r, f] = pending;
        pending = null;
        send(r, f, lastSent + 1000 / MAX_REMESH_PER_SEC);
      }
    };
  }

  return {
    request(rough, fine, now) {
      if (Math.abs(rough - sent[0]) < PROGRESS_EPSILON && Math.abs(fine - sent[1]) < PROGRESS_EPSILON) return;
      if (busy || now - lastSent < 1000 / MAX_REMESH_PER_SEC) {
        pending = [rough, fine];
        return;
      }
      pending = null;
      send(rough, fine, now);
    },
    dispose() {
      worker?.terminate();
      worker = null;
    },
  };
}
