/** The default world as one arrives in it, the cover of the demo (`public/templates/living-city.webp`). */
export const DEMO_COVER = '/templates/living-city.webp';
export const DEMO_PATH = '/play/demo';
export const STORE_PATH = '/templates';
export const DUEL_PATH = '/duel';
export const DUEL_ROOM_PATH = '/duel/room';
/** Songs shown in "Continue listening". */
export const CONTINUE_LIMIT = 5;
/** Worlds shown in the featured row. */
export const FEATURED_LIMIT = 6;
/** Section of the catalog songs: the target of "Browse demos". */
export const CATALOG_ANCHOR = '#library-catalog';
/** The world each catalog song opens in (store template ids of the launch templates): New York Skyline, Living City, Star Bastion. */
export const CATALOG_WORLDS: Readonly<Record<string, string>> = {
  'harvey-hindermyer-take-me-out-to-the-ball-game': '00000000-0000-7000-8000-000000000009',
  'aileen-stanley-everybody-loves-my-baby': '00000000-0000-7000-8000-000000000004',
  'marion-harris-when-alexander-takes-his-ragtime-band-to-france': '00000000-0000-7000-8000-00000000000d',
};
/** The main demo song opens in Living City (store template id of the launch template). */
export const DEMO_WORLD = '00000000-0000-7000-8000-000000000004';
