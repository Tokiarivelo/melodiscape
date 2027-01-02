'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import { loadCast, type CastMember } from '../api/cast.api';

export interface CastState<M = CastMember> {
  status: 'loading' | 'ready' | 'error';
  members: readonly M[];
  retry(): void;
}
const NOBODY: readonly CastMember[] = [];
/** One a song can make: those of the duel alone have no full model to show. */
export type SongMember = CastMember & { readonly modelUrl: string };

/** The characters a song can make, asked for only once `wanted`. */
export function useSongCast(wanted: boolean): CastState<SongMember> {
  const cast = useCast(wanted);
  const members = useMemo(() => cast.members.filter((m): m is SongMember => m.modelUrl !== null), [cast.members]);
  return { ...cast, members };
}

/** Every character anyone may see, those of the duel alone too, asked for only once `wanted`. */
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
  return { status: members ? 'ready' : failed ? 'error' : 'loading', members: members ?? NOBODY, retry };
}
