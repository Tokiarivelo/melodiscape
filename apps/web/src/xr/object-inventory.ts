/**
 * Inventory of the objects present in the world (cars, trees, buildings, animals…), read from the structure meshes of the
 * scene, with the model file each one draws, so the object viewer page can show them one by one. View-only: it reads
 * instance matrices, it never changes the world.
 *
 * Every kind is one `InstancedMesh` named `structures:<kind>` and every body variant one more, named
 * `structures:<kind>:<file>` (`structure-view.ts`); each is one entry here. Instances scaled to zero are hidden slots.
 */
import type { Object3D } from "three";
import { MODEL_FILES } from "./object-catalog";
import { MODELS } from "./shapes/model-catalog";

/** One kind (or body variant) of object in the world. */
export interface InventoryEntry {
  /** Mesh name, `structures:<kind>[:<variant>]`. */
  readonly id: string;
  /** Kind of the structure (`car`, `tree`, `recipe:shark`). */
  readonly kind: string;
  /** Body variant (model file or `look<n>`), null for the main body. */
  readonly variant: string | null;
  /** Instances shown now. */
  readonly count: number;
  /** Authored model file it draws (`car_sedan`), null for a procedural shape. */
  readonly file: string | null;
}

const PREFIX = "structures:";
/** Below this scale an instance is a hidden slot (the structure view parks unused slots at scale 0). */
const HIDDEN_SCALE = 1e-4;

interface InstancedLike {
  readonly name: string;
  readonly count: number;
  readonly instanceMatrix: { readonly array: ArrayLike<number> };
  readonly visible: boolean;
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

const FILES = new Set(MODEL_FILES);

/**
 * Model file drawn by a structure mesh: the body variant file, the building model of a variant index (`buildings`, from
 * `buildingModelsOf`), or the kind's own model; null for a procedural shape. Pure.
 */
export function modelFileOf(kind: string, variant: string | null, buildings: Readonly<Record<number, string>>): string | null {
  if (kind === 'building') return buildings[variant === null ? 0 : Number(variant)] ?? null;
  if (variant !== null && FILES.has(variant)) return variant;
  const own = MODELS[kind]?.file ?? (kind.startsWith('recipe:') ? kind.slice(7) : null);
  return own !== null && FILES.has(own) ? own : null;
}

/** Every kind and variant with at least one instance shown, sorted by kind then variant. */
export function inventoryOf(root: Object3D, buildings: Readonly<Record<number, string>> = {}): InventoryEntry[] {
  const out: InventoryEntry[] = [];
  for (const mesh of structureMeshes(root)) {
    const parsed = parseStructureName(mesh.name)!;
    const count = shownInstances(mesh.instanceMatrix.array, mesh.count).length;
    if (count > 0) out.push({ id: mesh.name, ...parsed, count, file: modelFileOf(parsed.kind, parsed.variant, buildings) });
  }
  return out.sort((a, b) => a.kind.localeCompare(b.kind) || (a.variant ?? "").localeCompare(b.variant ?? ""));
}
