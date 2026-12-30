'use client';

import { useEffect, useState } from 'react';
import { listCatalogSongs, type CatalogSong } from '@/lib/catalog-api';

/** The songs everybody has: the only ones two devices can both play. None when they cannot be read. */
export function useCatalogue(): readonly CatalogSong[] {
  const [songs, setSongs] = useState<readonly CatalogSong[]>([]);
  useEffect(() => {
    let gone = false;
    listCatalogSongs().then((all) => !gone && setSongs(all), () => undefined);
    return () => {
      gone = true;
    };
  }, []);
  return songs;
}
