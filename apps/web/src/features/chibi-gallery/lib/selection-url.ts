import type { ChibiSide } from '@/xr/chibi-viewer';
import { CHIBI_PARAMS, CHIBI_SIDES } from '../consts/chibi-gallery.consts';

/** What is chosen on `/chibi`: generation id, version id stage view and opponent. Null = not chosen (the page's default). */
export interface ChibiSelection {
  generation: string | null;
  version: string | null;
  side: ChibiSide | null;
  /** Generation id of the opponent, `none` for nobody, null for the page's choice. */
  rival: string | null;
  /** The outfit in its address form (`lib/wardrobe`), null for the figure's own clothes. */
  wear: string | null;
}

const isSide = (value: string | null): value is ChibiSide => CHIBI_SIDES.includes(value as ChibiSide);

/** Reads `?gen=&version=&view=&rival=&wear=`; an unknown view is ignored (ids are checked against the gallery by the page). Pure. */
export function readSelection(search: string): ChibiSelection {
  const params = new URLSearchParams(search);
  const side = params.get(CHIBI_PARAMS.side);
  return {
    generation: params.get(CHIBI_PARAMS.generation) || null,
    version: params.get(CHIBI_PARAMS.version) || null,
    side: isSide(side) ? side : null,
    rival: params.get(CHIBI_PARAMS.rival) || null,
    wear: params.get(CHIBI_PARAMS.wear) || null,
  };
}

/** The address search with the selection set (null values dropped), other parameters kept. Pure. */
export function selectionSearch(search: string, selection: ChibiSelection): string {
  const params = new URLSearchParams(search);
  const entries: [string, string | null][] = [
    [CHIBI_PARAMS.generation, selection.generation],
    [CHIBI_PARAMS.version, selection.version],
    [CHIBI_PARAMS.side, selection.side],
    [CHIBI_PARAMS.rival, selection.rival],
    [CHIBI_PARAMS.wear, selection.wear],
  ];
  for (const [key, value] of entries) {
    if (value) params.set(key, value);
    else params.delete(key);
  }
  const text = params.toString();
  return text ? `?${text}` : '';
}

/** The selection as read from the current address (browser only; empty on the server). */
export function readSelectionFromUrl(): ChibiSelection {
  return readSelection(typeof window === 'undefined' ? '' : window.location.search);
}

/** Keeps the selection in the address (no navigation, no reload), so a figurine can be shared or reloaded as it is. */
export function writeSelectionToUrl(selection: ChibiSelection): void {
  if (typeof window === 'undefined') return;
  const { pathname, search, hash } = window.location;
  const next = `${pathname}${selectionSearch(search, selection)}${hash}`;
  if (next !== `${pathname}${search}${hash}`) window.history.replaceState(window.history.state, '', next);
}

/** Absolute link to a selection, for the "copy link" button. */
export function selectionLink(selection: ChibiSelection): string {
  if (typeof window === 'undefined') return '';
  const { origin, pathname, search } = window.location;
  return `${origin}${pathname}${selectionSearch(search, selection)}`;
}
