/// <reference lib="webworker" />
/** Meshes the carved field off the main thread (tier `low`, spec 18 task 1.5). */
import type { ForgeField } from '../../engine/forge/field';
import { meshCarved } from '../../engine/forge/mesh-carved';
import type { MesherRequest, MesherResult } from './mesher';

let field: ForgeField | null = null;

self.onmessage = (event: MessageEvent<MesherRequest>) => {
  const msg = event.data;
  if (msg.type === 'field') {
    field = msg.field;
    return;
  }
  if (!field) return;
  const mesh = meshCarved(field, msg.rough, msg.fine, msg.stride);
  const result: MesherResult = { id: msg.id, ...mesh };
  (self as unknown as DedicatedWorkerGlobalScope).postMessage(result, [
    mesh.positions.buffer,
    mesh.normals.buffer,
    mesh.indices.buffer,
  ]);
};
