import type { Pair } from '@/engine/duel/types';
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
  /** A small picture, for the choices. */
  readonly portrait: string | null;
}

/** Only these fight: a character without a light version and its short moves would never hold the pace. */
export function fightersOf(cast: readonly CastMember[], name: (member: CastMember) => string): DuelFighter[] {
  return cast.flatMap((m) => (m.fightUrl && m.movesUrl ? [{ id: m.id, title: name(m), url: m.fightUrl, moves: m.movesUrl, yaw: m.yaw ?? 0, place: m.placeUrl ?? null, portrait: m.portraitUrl ?? null }] : []));
}

/** The opponent nobody chose. */
export const CHANCE = 'random';
/**
 * Who stands on the stage. An opponent left to chance is drawn by `luck` (0 to 1) and is never our own fighter; the same luck gives the same one, and changing ours leaves it there unless it is the one we take.
 * `luck` null: the first other one, for what must be the same each time.
 */
export function pairOf(all: readonly DuelFighter[], mine: string | null, theirs: string, luck: number | null): Pair<DuelFighter> | null {
  const us = all.find((f) => f.id === mine) ?? all[0];
  if (!us || all.length < 2) return null;
  const chosen = luck === null ? undefined : all.find((f) => f.id === theirs);
  if (chosen) return [us, chosen];
  const first = Math.min(all.length - 1, Math.floor((luck ?? 0) * all.length));
  const them = [...all.slice(first), ...all].find((f) => f !== us);
  return them ? [us, them] : null;
}
/** Another luck that draws somebody else among `n`. */
export const redrawn = (luck: number, n: number): number => (luck + (1 + Math.floor(Math.random() * Math.max(1, n - 1))) / Math.max(1, n)) % 1;
/** What fits under a small picture: a rank before the name does not, and the name is what is looked for. */
export const lastName = (title: string): string => title.split(' ').at(-1) ?? title;
