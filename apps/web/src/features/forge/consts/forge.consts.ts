import type { SculptStageId } from '@/engine/forge/types';

/** Baked forge objects served from `public/forge/<id>/` (spec 18 task 1.2). */
export const FORGE_OBJECTS = ['lion-study'] as const;
export type ForgeObjectId = (typeof FORGE_OBJECTS)[number];
export const DEFAULT_FORGE_OBJECT: ForgeObjectId = 'lion-study';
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
