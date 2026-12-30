'use client';

import { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import type { DuelSeat } from '@/templates/generated';
import { Room, type RoomSeen } from '../lib/net/room';
import type { Deal } from '../lib/net/talk';

const NOTHING = (): (() => void) => () => undefined;

/** The room of our place, as long as the page shows it. `first`: what we choose at the start; null until it is known. */
export function useRoom(seat: DuelSeat | null, first: { fighter: string; deal: Deal } | null): { room: Room | null; seen: RoomSeen | null } {
  const [room, setRoom] = useState<Room | null>(null);
  const start = useRef(first);
  useEffect(() => {
    start.current = first;
  });
  const known = first !== null;
  useEffect(() => {
    if (!seat || !known || !start.current) return;
    const made = new Room(seat, start.current);
    setRoom(made);
    return () => {
      made.close();
      setRoom(null);
    };
  }, [seat, known]);
  const seen = useSyncExternalStore(room?.subscribe ?? NOTHING, () => room?.seen() ?? null, () => null);
  return { room, seen };
}
