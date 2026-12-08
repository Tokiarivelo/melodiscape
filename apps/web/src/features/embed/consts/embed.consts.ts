/** Query parameter a native shell adds to the web app's URL (`?embed=pico`). */
export const EMBED_PARAM = 'embed';
/** Shells the web app knows. `pico`: the PICO OS app window (16-pico-port task 2.6). */
export const EMBED_MODES = ['pico'] as const;
export type EmbedMode = (typeof EMBED_MODES)[number];
/** `sessionStorage` key: in-app links drop the query, the tab keeps the mode until it closes. */
export const EMBED_STORAGE_KEY = 'mw.embed';
