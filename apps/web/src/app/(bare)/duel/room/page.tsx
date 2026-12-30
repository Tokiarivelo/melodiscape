import type { Metadata } from 'next';
import { RoomPage } from '@/features/duel';
import { parseGrade } from '@/xr/fight/fight-quality';

/** A room is for two: no search engine keeps its address, and no other site hears of it. */
export const metadata: Metadata = { robots: { index: false }, referrer: 'no-referrer' };

export default async function DuelRoomRoute({ searchParams }: { searchParams: Promise<{ id?: string | string[]; grade?: string | string[] }> }) {
  const { id, grade } = await searchParams;
  const room = typeof id === 'string' && /^[\w-]{1,32}$/.test(id) ? id : null;
  return <RoomPage grade={parseGrade(typeof grade === 'string' ? grade : null)} id={room} key={room} />;
}
