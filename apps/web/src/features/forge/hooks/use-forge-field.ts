'use client';

import { useEffect, useState } from 'react';
import { loadForgeField } from '../api/forge.api';
import type { ForgeObjectId } from '../consts/forge.consts';
import type { ForgeLoad } from '../interfaces/forge.types';

/** The baked field of a forge object, with its loading and error states. */
export function useForgeField(id: ForgeObjectId | null): ForgeLoad {
  const [load, setLoad] = useState<{ id: ForgeObjectId; value: ForgeLoad } | null>(null);
  useEffect(() => {
    if (id === null) return;
    let stale = false;
    loadForgeField(id)
      .then((field) => !stale && setLoad({ id, value: { status: 'ready', field } }))
      .catch(() => !stale && setLoad({ id, value: { status: 'error' } }));
    return () => {
      stale = true;
    };
  }, [id]);
  return load?.id === id ? load.value : { status: 'loading' };
}
