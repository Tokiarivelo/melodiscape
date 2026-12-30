import type { MessageKey } from '@/i18n';

export const CAST_API = '/api/chibi/cast';
/** The song waits this long for a figure to be read before it starts without it: a character weighs about 20 MB. */
export const MAKING_WAIT_MS = 45_000;
/** Before the song has started, the stage shows what it will have made by this share of it. */
export const POSTER_SHARE = 0.93;
/** The picture goes on being drawn this long after the user touched it, the song being paused. */
export const AWAKE_MS = 8000;
export const thumbnailOf = (id: string): string => `/making/${id}.webp`;

/** Chapters of every making (`engine/making`, and the chapters written in the files of machines). */
const CHAPTERS = [
  'armature', 'clay', 'shape', 'detail', 'paint', 'varnish', 'foundations', 'walls', 'openings', 'finish', 'lights', 'chassis', 'cabin', 'body', 'windows',
  'engine', 'gearbox', 'axles', 'wheels', 'base', 'frame', 'train', 'escapement', 'dial', 'case',
  'bogies', 'equipment', 'keel', 'frames', 'shaft', 'hull', 'deck', 'house', 'fitting', 'structure', 'wings', 'gear',
  'skin', 'rotor', 'grip', 'hanger', 'doors', 'cells', 'envelope', 'burner', 'basket', 'bottles', 'rigging', 'flame',
] as const;

/** The message of a chapter; null for one nobody named yet. */
export const chapterKey = (chapter: string): MessageKey<'making'> | null => {
  const known = CHAPTERS.find((c) => c === chapter);
  return known ? `chapter.${known}` : null;
};
