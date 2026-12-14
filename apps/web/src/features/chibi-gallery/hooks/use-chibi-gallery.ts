'use client';

import { useEffect, useState } from 'react';
import { ApiError } from '@/lib/api-error';
import { chibiGalleryApi, type ChibiGalleryApi, type Generation } from '../api/chibi-gallery.api';

export interface ChibiGalleryState {
  status: 'loading' | 'ready' | 'error';
  generations: Generation[];
  errorKey: string | null;
}

/** Loads the gallery once; a non-moderator gets the API's 404 as `errorKey = NOT_FOUND`. */
export function useChibiGallery(api: ChibiGalleryApi = chibiGalleryApi): ChibiGalleryState {
  const [state, setState] = useState<ChibiGalleryState>({ status: 'loading', generations: [], errorKey: null });
  useEffect(() => {
    let live = true;
    api.load().then(
      (gallery) => live && setState({ status: 'ready', generations: gallery.generations, errorKey: null }),
      (error: unknown) =>
        live && setState({ status: 'error', generations: [], errorKey: error instanceof ApiError ? error.code : 'UNKNOWN' }),
    );
    return () => {
      live = false;
    };
  }, [api]);
  return state;
}
