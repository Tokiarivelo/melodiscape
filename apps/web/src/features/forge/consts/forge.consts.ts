/** Baked forge objects served from `public/forge/<id>/` (spec 18 tasks 1.2, 2.1). */
export const FORGE_OBJECTS = ['iron-warden', 'lion-study'] as const;
export type ForgeObjectId = (typeof FORGE_OBJECTS)[number];
export const DEFAULT_FORGE_OBJECT: ForgeObjectId = 'iron-warden';

export interface ForgeCatalogEntry {
  readonly id: ForgeObjectId;
  /** i18n key of its name. */
  readonly name: `object.${ForgeObjectId}`;
  /** An authored model for the paint stage (`model.glb`); without it the carved stone stays to the end. */
  readonly model: boolean;
}

export const FORGE_CATALOG: readonly ForgeCatalogEntry[] = [
  { id: 'iron-warden', name: 'object.iron-warden', model: true },
  { id: 'lion-study', name: 'object.lion-study', model: false },
];

export function isForgeObject(value: string | null | undefined): value is ForgeObjectId {
  return FORGE_OBJECTS.includes(value as ForgeObjectId);
}
export const FORGE_FIELD_SCHEMA = 'music-world.forge-field.v1';
export const LIBRARY_ROUTE = '/';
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
