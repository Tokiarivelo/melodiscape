'use client';

import { useCallback, useState } from 'react';
import { MAKING_WAIT_MS } from '../consts/making.consts';
import { writeMakeToUrl, type Make } from '../lib/make';

export interface MakingState {
  /** Null: the song builds a world. */
  make: Make | null;
  /** Changes what the song builds, keeps it in the address and plays the song from its start. */
  choose(make: Make | null): void;
}

/** What the song of this page builds. `replay` starts the song again once the new thing can be seen, `waitMs` later at most. */
export function useMaking(initial: Make | null, replay: (waitMs?: number) => void): MakingState {
  const [make, setMake] = useState(initial);
  const choose = useCallback(
    (next: Make | null) => {
      setMake(next);
      writeMakeToUrl(next);
      replay(next ? MAKING_WAIT_MS : undefined);
    },
    [replay],
  );
  return { make, choose };
}
