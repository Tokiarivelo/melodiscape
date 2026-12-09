import { placeObject, removePlaced, updatePlaced, type PlacedObject } from '@/features/map-creator';
import type { Template } from '@/templates/generated';

/** Pure edits of a song's layout (17-directed-layouts phase 2): every function returns a new layout. No React. */

export type Layout = NonNullable<Template['layout']>;
export type Step = Layout['sequence'][number];
export type Patch = Layout['patches'][number];
export type District = NonNullable<Step['district']>;

export const WEIGHT_RANGE = { min: 0, max: 10 } as const;
export const RADIUS_RANGE = { min: 0.05, max: 0.6 } as const;
/** Sliders of a placed object: metres from the centre of the plate (the schema allows ±64). */
export const PLACED_RANGE_M = 40;

const clamp = (v: number, min: number, max: number): number => (Number.isFinite(v) ? Math.min(max, Math.max(min, v)) : min);
const round = (v: number): number => Math.round(v * 100) / 100;

export function setStepWeight(layout: Layout, index: number, weight: number): Layout {
  const sequence = layout.sequence.map((s, i) => (i === index ? { ...s, weight: round(clamp(weight, WEIGHT_RANGE.min, WEIGHT_RANGE.max)) } : s));
  return { ...layout, sequence };
}

export function setStepDistrict(layout: Layout, index: number, district: District | null): Layout {
  const sequence = layout.sequence.map((s, i) => (i === index ? { ...s, district } : s));
  return { ...layout, sequence };
}

/** Move or resize a patch (normalized plate coordinates −1..1, radius a share of the half plate). */
export function setPatch(layout: Layout, id: string, change: Partial<Pick<Patch, 'x' | 'z' | 'radius'>>): Layout {
  const patches = layout.patches.map((p) =>
    p.id !== id
      ? p
      : {
          ...p,
          x: round(clamp(change.x ?? p.x, -1, 1)),
          z: round(clamp(change.z ?? p.z, -1, 1)),
          radius: round(clamp(change.radius ?? p.radius, RADIUS_RANGE.min, RADIUS_RANGE.max)),
        },
  );
  return { ...layout, patches };
}

/** A town or a city: its steps stand on the base plan (districts), not in patches. */
export function isTownLayout(layout: Layout): boolean {
  return layout.patches.length === 0;
}

/** Display name of an object kind: the recipe or built-in name, words spaced (data, like the editor's inventory). */
export function kindLabel(kind: string): string {
  const name = kind.startsWith('recipe:') ? kind.slice('recipe:'.length) : kind;
  const spaced = name.replace(/_/g, ' ');
  return spaced.charAt(0).toUpperCase() + spaced.slice(1);
}

/** The template with this layout: the map model's placed-object edits work on a template. */
function onTemplate(template: Template, layout: Layout): Template {
  return { ...template, layout };
}

/** Put one object on a spot of the world (metres from the centre of the plate); null when it cannot be placed. */
export function placeOn(template: Template, layout: Layout, kind: string, x: number, z: number): Layout | null {
  const { template: next, id } = placeObject(onTemplate(template, layout), kind as PlacedObject['kind'], x, z);
  return id === null ? null : (next.layout ?? null);
}

export function movePlacedTo(template: Template, layout: Layout, id: string, change: { x?: number; z?: number }): Layout {
  return updatePlaced(onTemplate(template, layout), id, change).layout ?? layout;
}

export function removePlacedObject(template: Template, layout: Layout, id: string): Layout {
  return removePlaced(onTemplate(template, layout), [id]).layout ?? layout;
}
