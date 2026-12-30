/** Our place in a room, kept as long as the tab: the page loaded again comes back to it. The token never leaves this tab but to the server. */
import { DuelSeatSchema, type DuelSeat } from '@/templates/generated';

const KEY = 'mw.duel.seat';
export function keepSeat(seat: DuelSeat): void {
  try {
    sessionStorage.setItem(KEY, JSON.stringify(seat));
  } catch {
    // A browser that keeps nothing still plays, until the page is loaded again.
  }
}
/** What this tab kept, as it is written. */
export function keptSeat(): string | null {
  try {
    return sessionStorage.getItem(KEY);
  } catch {
    return null;
  }
}
/** The place it gives in this room, if the room can still be open. */
export function seatIn(room: string, kept: string | null): DuelSeat | null {
  try {
    const seat = DuelSeatSchema.safeParse(JSON.parse(kept ?? 'null')).data;
    return seat && seat.room === room && Date.parse(seat.closesAt) > Date.now() ? seat : null;
  } catch {
    return null;
  }
}
export function dropSeat(): void {
  try {
    sessionStorage.removeItem(KEY);
  } catch {
    // Nothing was kept.
  }
}
