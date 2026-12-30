import type { CastMember } from '@/features/making';

/** A character of the cast that has a light version to fight with. */
export interface DuelFighter {
  readonly id: string;
  readonly title: string;
  readonly url: string;
  readonly yaw: number;
  /** Its own place, where a duel may be held. */
  readonly place: string | null;
}

/** Only these fight: a character without a light version would never hold the pace. */
export function fightersOf(cast: readonly CastMember[], name: (member: CastMember) => string): DuelFighter[] {
  return cast.flatMap((m) => (m.fightUrl ? [{ id: m.id, title: name(m), url: m.fightUrl, yaw: m.yaw ?? 0, place: m.placeUrl ?? null }] : []));
}
