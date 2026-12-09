'use client';

import { useCallback, useEffect, useState } from 'react';
import { ApiError } from '@/lib/api-error';
import { deleteFromCollection, listCollection, type ForgedObject } from '../api/forge.api';

export interface CollectionApi {
  list(): Promise<{ items: ForgedObject[] }>;
  remove(id: string): Promise<void>;
}

const DEFAULT_API: CollectionApi = { list: listCollection, remove: deleteFromCollection };

export type CollectionStatus = 'loading' | 'ready' | 'signedOut' | 'error';

export interface CollectionState {
  status: CollectionStatus;
  items: ForgedObject[];
  /** API error code of the last failure (list or delete). */
  errorCode: string | null;
  /** Id being deleted, for a busy button. */
  removing: string | null;
  remove(id: string): void;
  retry(): void;
}

const codeOf = (e: unknown) => (e instanceof ApiError ? e.code : 'UNKNOWN');

/** The signed-in user's forge collection (spec 18 task 9.3); 401 reads as signed out, not as an error. */
export function useCollection(api: CollectionApi = DEFAULT_API): CollectionState {
  const [status, setStatus] = useState<CollectionStatus>('loading');
  const [items, setItems] = useState<ForgedObject[]>([]);
  const [errorCode, setErrorCode] = useState<string | null>(null);
  const [removing, setRemoving] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let alive = true;
    api
      .list()
      .then((page) => {
        if (!alive) return;
        setItems(page.items);
        setStatus('ready');
      })
      .catch((e: unknown) => {
        if (!alive) return;
        const signedOut = e instanceof ApiError && e.status === 401;
        setErrorCode(signedOut ? null : codeOf(e));
        setStatus(signedOut ? 'signedOut' : 'error');
      });
    return () => {
      alive = false;
    };
  }, [api, attempt]);

  const remove = useCallback(
    (id: string) => {
      setRemoving(id);
      setErrorCode(null);
      api
        .remove(id)
        .then(() => setItems((all) => all.filter((o) => o.id !== id)))
        .catch((e: unknown) => setErrorCode(codeOf(e)))
        .finally(() => setRemoving(null));
    },
    [api],
  );
  const retry = useCallback(() => {
    setStatus('loading');
    setAttempt((n) => n + 1);
  }, []);
  return { status, items, errorCode, removing, remove, retry };
}
