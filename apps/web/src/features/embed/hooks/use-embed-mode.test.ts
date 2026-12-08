import { describe, expect, it } from 'vitest';
import { EMBED_STORAGE_KEY } from '../consts/embed.consts';
import { resolveEmbedMode } from './use-embed-mode';

function memory(): Storage {
  const m = new Map<string, string>();
  return {
    getItem: (k) => m.get(k) ?? null,
    setItem: (k, v) => void m.set(k, v),
    removeItem: (k) => void m.delete(k),
    clear: () => m.clear(),
    key: () => null,
    get length() {
      return m.size;
    },
  };
}

describe('resolveEmbedMode', () => {
  it('reads ?embed=pico and keeps it for the in-app navigations that drop the query', () => {
    const s = memory();
    expect(resolveEmbedMode('?embed=pico', s)).toBe('pico');
    expect(s.getItem(EMBED_STORAGE_KEY)).toBe('pico');
    expect(resolveEmbedMode('', s)).toBe('pico');
  });

  it('is off by default and ignores unknown shells', () => {
    const s = memory();
    expect(resolveEmbedMode('', s)).toBeNull();
    expect(resolveEmbedMode('?embed=quest', s)).toBeNull();
    expect(s.getItem(EMBED_STORAGE_KEY)).toBeNull();
  });

  it('leaves the mode with ?embed=none', () => {
    const s = memory();
    resolveEmbedMode('?embed=pico', s);
    expect(resolveEmbedMode('?embed=none', s)).toBeNull();
    expect(resolveEmbedMode('', s)).toBeNull();
  });

  it('still honours the URL when storage is blocked', () => {
    const blocked = { getItem: () => { throw new Error('blocked'); }, setItem: () => { throw new Error('blocked'); }, removeItem: () => undefined };
    expect(resolveEmbedMode('?embed=pico', blocked)).toBe('pico');
    expect(resolveEmbedMode('', null)).toBeNull();
  });
});
