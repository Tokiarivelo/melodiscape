import type { Generation } from '../api/chibi-gallery.api';
import { ANIMATED_VERSION, NO_RIVAL } from '../consts/chibi-gallery.consts';

/** A figure that can stand opposite the one on stage. */
export interface Rival {
  id: string;
  title: string;
  url: string;
  yaw: number;
  /** Fine detail for the cinema mode. */
  detail: string | null;
  /** The place it belongs to; another figure can stand in it. */
  place: string | null;
}

/** Every figure with moves. Pure. */
export function rivalsOf(generations: readonly Generation[]): Rival[] {
  return generations.flatMap((g) => {
    const v = g.versions.find((version) => version.id === ANIMATED_VERSION);
    return v?.modelUrl ? [{ id: g.id, title: g.title, url: v.modelUrl, yaw: v.yaw, detail: v.detailUrl ?? null, place: v.placeUrl ?? null }] : [];
  });
}

/** What `placeUrlOf` takes besides the id of a generation: the figure's own place, the plain studio. */
export const OWN_PLACE = 'own';
export const NO_PLACE = 'none';

/** The file of the chosen place; null for the studio, and for a figure that has no place of its own. Pure. */
export function placeUrlOf(rivals: readonly Rival[], own: string | null, chosen: string): string | null {
  if (chosen === NO_PLACE) return null;
  return chosen === OWN_PLACE ? own : (rivals.find((r) => r.id === chosen)?.place ?? null);
}

/** The chosen opponent; when nobody was chosen (or an unknown one), the first figure that is not the one on stage. Pure. */
export function rivalFor(rivals: readonly Rival[], shown: string | null, chosen: string | null): Rival | null {
  if (chosen === NO_RIVAL) return null;
  return rivals.find((r) => r.id === chosen) ?? rivals.find((r) => r.id !== shown) ?? null;
}
