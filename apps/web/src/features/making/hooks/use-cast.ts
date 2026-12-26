'use client';

import { useCallback, useEffect, useState } from 'react';
import { loadCast, type CastMember } from '../api/cast.api';

export interface CastState {
  status: 'loading' | 'ready' | 'error';
  members: readonly CastMember[];
  retry(): void;
}

/** The characters, asked for only once `wanted`. */
export function useCast(wanted: boolean): CastState {
  const [members, setMembers] = useState<readonly CastMember[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [round, setRound] = useState(0);
  useEffect(() => {
    if (!wanted || members) return;
    let alive = true;
    loadCast().then(
      (cast) => alive && setMembers(cast),
      () => alive && setFailed(true),
    );
    return () => {
      alive = false;
    };
  }, [wanted, members, round]);
  const retry = useCallback(() => {
    setFailed(false);
    setRound((r) => r + 1);
  }, []);
  return { status: members ? 'ready' : failed ? 'error' : 'loading', members: members ?? [], retry };
}
