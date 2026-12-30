import type { CastMember } from '@/features/making';

/** A character of the cast that has a light version to fight with. */
export interface DuelFighter {
  readonly id: string;
  readonly title: string;
  readonly url: string;
  /** The short moves every fighter needs, for its own joints. */
  readonly moves: string;
  readonly yaw: number;
  /** Its own place, where a duel may be held. */
  readonly place: string | null;
}

/** Only these fight: a character without a light version and its short moves would never hold the pace. */
export function fightersOf(cast: readonly CastMember[], name: (member: CastMember) => string): DuelFighter[] {
  return cast.flatMap((m) => (m.fightUrl && m.movesUrl ? [{ id: m.id, title: name(m), url: m.fightUrl, moves: m.movesUrl, yaw: m.yaw ?? 0, place: m.placeUrl ?? null }] : []));
}
