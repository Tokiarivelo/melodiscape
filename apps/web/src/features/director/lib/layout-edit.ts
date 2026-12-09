import type { Template } from '@/templates/generated';

/** Pure edits of a song's layout (17-directed-layouts phase 2): every function returns a new layout. No React. */

export type Layout = NonNullable<Template['layout']>;
export type Step = Layout['sequence'][number];
export type Patch = Layout['patches'][number];
export type District = NonNullable<Step['district']>;

export const WEIGHT_RANGE = { min: 0, max: 10 } as const;
export const RADIUS_RANGE = { min: 0.05, max: 0.6 } as const;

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
