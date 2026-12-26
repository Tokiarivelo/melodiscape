import { describe, expect, it } from 'vitest';
import { makeSearch, makeText, parseMake } from './make';

describe('what a song makes, in the address', () => {
  it('reads a character, an object, or the first of its kind', () => {
    expect(parseMake('chibi:gen9-ondin')).toEqual({ kind: 'chibi', id: 'gen9-ondin' });
    expect(parseMake('object:castle')).toEqual({ kind: 'object', id: 'castle' });
    expect(parseMake('chibi')).toEqual({ kind: 'chibi', id: null });
  });
  it('never lets an unknown name through', () => {
    expect(parseMake('object:../../secret')).toEqual({ kind: 'object', id: null });
    expect(parseMake('chibi:../x')).toEqual({ kind: 'chibi', id: null });
    for (const wrong of [undefined, null, '', 'world', 'chibi:a:b', ['chibi', 'object']]) expect(parseMake(wrong)).toBeNull();
  });
  it('writes it next to the other choices, and a world takes it away', () => {
    const make = { kind: 'object', id: 'castle' } as const;
    expect(makeText(make)).toBe('object:castle');
    expect(parseMake(new URLSearchParams(makeSearch('?template=abc', make)).get('make'))).toEqual(make);
    expect(makeSearch('?template=abc&make=chibi', null)).toBe('?template=abc');
    expect(makeSearch('?make=chibi', null)).toBe('');
  });
});
