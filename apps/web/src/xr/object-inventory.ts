/**
 * Inventory of the objects present in the world (cars, trees, buildings, animals…), read from the structure meshes of the
 * scene, so a viewer can look at them one by one. View-only: it reads instance matrices, it never changes the world.
 *
 * Every kind is one `InstancedMesh` named `structures:<kind>` and every body variant one more, named
 * `structures:<kind>:<file>` (`structure-view.ts`); each is one entry here. Instances scaled to zero are hidden slots.
 */
import type { Object3D } from "three";

/** One kind (or body variant) of object in the world. */
export interface InventoryEntry {
  /** Mesh name, `structures:<kind>[:<variant>]`: the id passed to `focusOf`. */
  readonly id: string;
  /** Kind of the structure (`car`, `tree`, `recipe:shark`). */
  readonly kind: string;
  /** Body variant (model file or `look<n>`), null for the main body. */
  readonly variant: string | null;
  /** Instances shown now. */
  readonly count: number;
}

/** Where one instance stands, in scene world coordinates, and how big it is (bounding radius, metres). */
export interface InventoryFocus {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  readonly radius: number;
}

const PREFIX = "structures:";
/** Below this scale an instance is a hidden slot (the structure view parks unused slots at scale 0). */
const HIDDEN_SCALE = 1e-4;

interface InstancedLike {
  readonly name: string;
  readonly count: number;
  readonly instanceMatrix: { readonly array: ArrayLike<number> };
  readonly matrixWorld: { readonly elements: ArrayLike<number> };
  readonly geometry: { boundingSphere: { radius: number; center: { x: number; y: number; z: number } } | null; computeBoundingSphere(): void };
  readonly visible: boolean;
  updateWorldMatrix(parents: boolean, children: boolean): void;
}

function isInstanced(o: Object3D): o is Object3D & InstancedLike {
  return (o as { isInstancedMesh?: boolean }).isInstancedMesh === true;
}

/** Splits a mesh name into kind and variant; null when it is not a structure mesh. Pure. */
export function parseStructureName(name: string): { kind: string; variant: string | null } | null {
  if (!name.startsWith(PREFIX)) return null;
  const rest = name.slice(PREFIX.length);
  // A kind may itself hold one colon (`recipe:shark`); a variant is what follows it.
  const parts = rest.split(":");
  const kindParts = parts[0] === "recipe" ? 2 : 1;
  const kind = parts.slice(0, kindParts).join(":");
  if (!kind) return null;
  const variant = parts.slice(kindParts).join(":");
  return { kind, variant: variant || null };
}

/** Indices of the instances shown now (scale above zero), in slot order. Pure. */
export function shownInstances(matrices: ArrayLike<number>, count: number): number[] {
  const out: number[] = [];
  for (let k = 0; k < count; k++) {
    const b = k * 16;
    const sx = Math.hypot(matrices[b]!, matrices[b + 1]!, matrices[b + 2]!);
    if (sx > HIDDEN_SCALE) out.push(k);
  }
  return out;
}

function structureMeshes(root: Object3D): (Object3D & InstancedLike)[] {
  const out: (Object3D & InstancedLike)[] = [];
  root.traverse((o) => {
    if (isInstanced(o) && o.visible && parseStructureName(o.name)) out.push(o);
  });
  return out;
}

/** Every kind and variant with at least one instance shown, sorted by kind then variant. */
export function inventoryOf(root: Object3D): InventoryEntry[] {
  const out: InventoryEntry[] = [];
  for (const mesh of structureMeshes(root)) {
    const parsed = parseStructureName(mesh.name)!;
    const count = shownInstances(mesh.instanceMatrix.array, mesh.count).length;
    if (count > 0) out.push({ id: mesh.name, ...parsed, count });
  }
  return out.sort((a, b) => a.kind.localeCompare(b.kind) || (a.variant ?? "").localeCompare(b.variant ?? ""));
}

/** Position and size of the `index`-th shown instance of the mesh `id` (wraps around), or null when there is none. */
export function focusOf(root: Object3D, id: string, index: number): InventoryFocus | null {
  const mesh = structureMeshes(root).find((m) => m.name === id);
  if (!mesh) return null;
  const shown = shownInstances(mesh.instanceMatrix.array, mesh.count);
  if (shown.length === 0) return null;
  const k = shown[((index % shown.length) + shown.length) % shown.length]!;
  mesh.updateWorldMatrix(true, false);
  if (!mesh.geometry.boundingSphere) mesh.geometry.computeBoundingSphere();
  const sphere = mesh.geometry.boundingSphere!;
  const a = mesh.instanceMatrix.array;
  const w = mesh.matrixWorld.elements;
  const b = k * 16;
  // instance matrix (column-major) applied to the sphere centre, then the mesh's world matrix
  const c = sphere.center;
  const lx = a[b]! * c.x + a[b + 4]! * c.y + a[b + 8]! * c.z + a[b + 12]!;
  const ly = a[b + 1]! * c.x + a[b + 5]! * c.y + a[b + 9]! * c.z + a[b + 13]!;
  const lz = a[b + 2]! * c.x + a[b + 6]! * c.y + a[b + 10]! * c.z + a[b + 14]!;
  const x = w[0]! * lx + w[4]! * ly + w[8]! * lz + w[12]!;
  const y = w[1]! * lx + w[5]! * ly + w[9]! * lz + w[13]!;
  const z = w[2]! * lx + w[6]! * ly + w[10]! * lz + w[14]!;
  const instanceScale = Math.max(Math.hypot(a[b]!, a[b + 1]!, a[b + 2]!), Math.hypot(a[b + 4]!, a[b + 5]!, a[b + 6]!), Math.hypot(a[b + 8]!, a[b + 9]!, a[b + 10]!));
  const worldScale = Math.hypot(w[0]!, w[1]!, w[2]!);
  return { x, y, z, radius: sphere.radius * instanceScale * worldScale };
}
