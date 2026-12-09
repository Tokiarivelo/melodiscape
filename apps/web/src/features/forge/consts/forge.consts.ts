import type { SculptStageId } from '@/engine/forge/types';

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

export const STAGE_KEYS: Readonly<Record<SculptStageId, `stage.${SculptStageId}`>> = {
  block: 'stage.block',
  rough: 'stage.rough',
  refine: 'stage.refine',
  detail: 'stage.detail',
  paint: 'stage.paint',
  light: 'stage.light',
  reveal: 'stage.reveal',
};
