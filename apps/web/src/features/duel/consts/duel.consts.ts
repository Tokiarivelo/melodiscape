export const LIBRARY_ROUTE = '/';
export const DUEL_ROUTE = '/duel';
/** Seconds of the rehearsal shown when it does not start by itself (reduced motion): both have come in and stand on guard. */
export const GUARD_AT_S = 4.6;
/** The picture of a fighter's place (`public/duel/places`, 320 x 200), by the id of the fighter. */
export const placePicture = (id: string): string => `/duel/places/${id}.webp`;
/** How long a combo is told before the next one, in the menus. */
export const TIP_STAYS_S = 9;
