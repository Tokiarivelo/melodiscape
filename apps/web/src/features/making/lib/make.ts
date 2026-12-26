import { MAKING_OBJECTS } from '@/engine/making/objects';

/** What a song makes in place of a world: one character or one object. A null id is the first of its kind. */
export interface Make {
  readonly kind: 'chibi' | 'object';
  readonly id: string | null;
}

export const MAKE_PARAM = 'make';
const CHIBI_ID = /^[a-z0-9][a-z0-9-]{0,63}$/;

/** Reads `?make=chibi:<generation>` or `?make=object:<model>`; null (a world) for anything else. */
export function parseMake(value: string | string[] | null | undefined): Make | null {
  if (typeof value !== 'string') return null;
  const [kind, id, ...rest] = value.split(':');
  if ((kind !== 'chibi' && kind !== 'object') || rest.length > 0) return null;
  if (!id) return { kind, id: null };
  const known = kind === 'chibi' ? CHIBI_ID.test(id) : MAKING_OBJECTS.some((o) => o.id === id);
  return { kind, id: known ? id : null };
}

export const makeText = (make: Make): string => (make.id ? `${make.kind}:${make.id}` : make.kind);

/** The address with that choice; a world drops the parameter. Pure. */
export function makeSearch(search: string, make: Make | null): string {
  const params = new URLSearchParams(search);
  if (make) params.set(MAKE_PARAM, makeText(make));
  else params.delete(MAKE_PARAM);
  const text = params.toString();
  return text ? `?${text}` : '';
}

/** Keeps the choice in the address without navigating, so the page can be shared or reloaded as it is. */
export function writeMakeToUrl(make: Make | null): void {
  if (typeof window === 'undefined') return;
  const { pathname, search, hash } = window.location;
  window.history.replaceState(window.history.state, '', `${pathname}${makeSearch(search, make)}${hash}`);
}
