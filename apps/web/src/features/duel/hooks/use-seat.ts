'use client';

import { useCallback, useMemo, useState, useSyncExternalStore } from 'react';
import { ApiError } from '@/lib/api-error';
import type { DuelSeat } from '@/templates/generated';
import { joinRoom, openRoom } from '../api/rooms.api';
import { roomLink } from '../consts/room.consts';
import { dropSeat, keepSeat, keptSeat, seatIn } from '../lib/net/seats';

export interface SeatState {
  readonly seat: DuelSeat | null;
  /** We looked for a place kept by this tab. */
  readonly looked: boolean;
  readonly busy: boolean;
  /** Code of what went wrong. */
  readonly error: string | null;
  make(): Promise<void>;
  join(): Promise<void>;
  /** Gives the place up. */
  drop(): void;
}

const NEVER = (): (() => void) => () => undefined;

/** A place in the room of the link (`id`), or in a new one. */
export function useSeat(id: string | null): SeatState {
  /** Undefined on the server, which knows nothing of this tab. */
  const kept = useSyncExternalStore<string | null | undefined>(NEVER, keptSeat, () => undefined);
  /** Taken here (or given up, null); until then, the place this tab had. */
  const [taken, setTaken] = useState<DuelSeat | null | undefined>(undefined);
  const before = useMemo(() => (id && kept ? seatIn(id, kept) : null), [id, kept]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const take = useCallback(async (from: () => Promise<DuelSeat>) => {
    setBusy(true);
    setError(null);
    try {
      const seat = await from();
      keepSeat(seat);
      // The address becomes the link; the page stays as it is.
      window.history.replaceState(null, '', roomLink(seat.room));
      setTaken(seat);
    } catch (e) {
      setError(e instanceof ApiError ? e.code : 'UNKNOWN');
    } finally {
      setBusy(false);
    }
  }, []);
  const make = useCallback(() => take(openRoom), [take]);
  const join = useCallback(() => take(() => joinRoom(id ?? '')), [take, id]);
  const drop = useCallback(() => {
    dropSeat();
    setTaken(null);
  }, []);
  return { seat: taken === undefined ? before : taken, looked: kept !== undefined, busy, error, make, join, drop };
}
