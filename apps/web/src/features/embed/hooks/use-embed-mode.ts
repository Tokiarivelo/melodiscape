'use client';

import { useSyncExternalStore } from 'react';
import { EMBED_MODES, EMBED_PARAM, EMBED_STORAGE_KEY, type EmbedMode } from '../consts/embed.consts';

const known = (value: string | null | undefined): EmbedMode | null =>
  (EMBED_MODES as readonly string[]).includes(value ?? '') ? (value as EmbedMode) : null;

/**
 * The shell the page runs in, from `?embed=` or, after an in-app navigation dropped the query, the tab's stored choice.
 * `?embed=none` leaves the mode. Pure; `storage` is `sessionStorage` in the browser (null when blocked).
 */
export function resolveEmbedMode(search: string, storage: Pick<Storage, 'getItem' | 'setItem' | 'removeItem'> | null): EmbedMode | null {
  const asked = new URLSearchParams(search).get(EMBED_PARAM);
  try {
    if (asked === 'none') {
      storage?.removeItem(EMBED_STORAGE_KEY);
      return null;
    }
    const mode = known(asked);
    if (mode) {
      storage?.setItem(EMBED_STORAGE_KEY, mode);
      return mode;
    }
    return known(storage?.getItem(EMBED_STORAGE_KEY));
  } catch {
    return known(asked); // blocked storage: only the URL counts
  }
}

function sessionStore(): Storage | null {
  try {
    return window.sessionStorage;
  } catch {
    return null;
  }
}

const noSubscription = () => () => {};

/** The embed mode of this tab (null outside a native shell, and on the server). */
export function useEmbedMode(): EmbedMode | null {
  return useSyncExternalStore(
    noSubscription, // the mode is fixed for the page's life
    () => resolveEmbedMode(window.location.search, sessionStore()),
    () => null,
  );
}
