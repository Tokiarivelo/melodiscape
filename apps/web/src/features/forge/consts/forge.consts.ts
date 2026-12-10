/** Baked forge objects served from `public/forge/<id>/` (spec 18 tasks 1.2, 2.1). */
export const FORGE_OBJECTS = [
  'iron-warden',
  'lyra-strand',
  'bassbreaker',
  'echo-fox',
  'hollow-regent',
  'lion-study',
  'cottage',
  'lighthouse',
  'townhouse',
  'music-box',
] as const;
export type ForgeObjectId = (typeof FORGE_OBJECTS)[number];
export const DEFAULT_FORGE_OBJECT: ForgeObjectId = 'iron-warden';

export type ForgeFamily = 'sculpt' | 'build' | 'assemble';

export interface ForgeCatalogEntry {
  readonly id: ForgeObjectId;
  readonly family: ForgeFamily;
  /** i18n key of its name. */
  readonly name: `object.${ForgeObjectId}`;
  /** An authored model for the paint stage (`model.glb`); without it the carved stone stays to the end. */
  readonly model: boolean;
}

export const FORGE_CATALOG: readonly ForgeCatalogEntry[] = [
  { id: 'iron-warden', family: 'sculpt', name: 'object.iron-warden', model: true },
  { id: 'lyra-strand', family: 'sculpt', name: 'object.lyra-strand', model: true },
  { id: 'bassbreaker', family: 'sculpt', name: 'object.bassbreaker', model: true },
  { id: 'echo-fox', family: 'sculpt', name: 'object.echo-fox', model: true },
  { id: 'hollow-regent', family: 'sculpt', name: 'object.hollow-regent', model: true },
  { id: 'lion-study', family: 'sculpt', name: 'object.lion-study', model: false },
  { id: 'cottage', family: 'build', name: 'object.cottage', model: false },
  { id: 'lighthouse', family: 'build', name: 'object.lighthouse', model: false },
  { id: 'townhouse', family: 'build', name: 'object.townhouse', model: false },
  { id: 'music-box', family: 'assemble', name: 'object.music-box', model: false },
];

export function isForgeObject(value: string | null | undefined): value is ForgeObjectId {
  return FORGE_OBJECTS.includes(value as ForgeObjectId);
}
export const FORGE_FIELD_SCHEMA = 'music-world.forge-field.v1';
export const LIBRARY_ROUTE = '/';
export const FORGE_ROUTE = '/forge';
export const COLLECTION_ROUTE = '/forge/collection';
export const COLLECTION_URL = '/api/forge/collection';
export const SIGN_IN_ROUTE = '/sign-in';

/** Link that replays a kept object on the forge page. */
export function replayHref(objectId: ForgeObjectId): string {
  return `${FORGE_ROUTE}?object=${encodeURIComponent(objectId)}`;
}
/** Featured polished village a forged object is placed in (its models are drawn there; spec 18 task 11.2). */
export const PLACE_WORLD_TEMPLATE = 'rustic-village';
export const EDITOR_ROUTE = '/editor';

/** True when the object can stand in a world: a figurine with its authored model, or any build or machine. */
export function isPlaceable(objectId: ForgeObjectId): boolean {
  const entry = FORGE_CATALOG.find((e) => e.id === objectId);
  return entry !== undefined && (entry.model || entry.family !== 'sculpt');
}

/** "Place in a world": the editor on a polished village with the object as a landmark (`forge_<id>`), or null. */
export function placeHref(objectId: ForgeObjectId): string | null {
  if (!isPlaceable(objectId)) return null;
  const file = `forge_${objectId.replace(/-/g, '_')}`;
  return `${EDITOR_ROUTE}?from=${PLACE_WORLD_TEMPLATE}&place=${file}`;
}
/** Keyboard seek step, seconds (design system keyboard map). */
export const SEEK_STEP_SEC = 5;

/** Every stage id of the three families (sculpt, build, assemble). */
export const STAGE_IDS = [
  'block', 'rough', 'refine', 'detail', 'paint', 'light', 'reveal',
  'ground', 'structure', 'rooms', 'furniture', 'roof', 'finish',
  'parts', 'subassemblies', 'body', 'wiring', 'run',
] as const;
export type StageId = (typeof STAGE_IDS)[number];

/** i18n key of a stage label; an unknown stage id (new object data) reads as a generic step. */
export function stageKey(id: string): `stage.${StageId}` | 'stage.other' {
  return (STAGE_IDS as readonly string[]).includes(id) ? (`stage.${id}` as `stage.${StageId}`) : 'stage.other';
}
