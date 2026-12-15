import { afterEach, describe, expect, it } from 'vitest';
import { readSelection, selectionSearch, writeSelectionToUrl } from './selection-url';

afterEach(() => window.history.replaceState(null, '', '/'));

describe('chibi selection in the address', () => {
  it('reads gen, version and view; drops an unknown view and empty values', () => {
    expect(readSelection('?gen=gen4-doom-ai&version=final&view=back')).toEqual({
      generation: 'gen4-doom-ai',
      version: 'final',
      side: 'back',
    });
    expect(readSelection('?gen=&view=top')).toEqual({ generation: null, version: null, side: null });
  });

  it('writes the selection, keeps other parameters and drops null values', () => {
    expect(selectionSearch('?embed=pico&version=old', { generation: 'g1', version: null, side: 'side' })).toBe(
      '?embed=pico&gen=g1&view=side',
    );
    expect(selectionSearch('?gen=g1', { generation: null, version: null, side: null })).toBe('');
  });

  it('round-trips through the browser address without navigating', () => {
    window.history.replaceState(null, '', '/chibi#top');
    writeSelectionToUrl({ generation: 'bench1-doom-engines', version: 'hunyuan2mv', side: 'three-quarter' });
    expect(window.location.pathname).toBe('/chibi');
    expect(window.location.hash).toBe('#top');
    expect(readSelection(window.location.search)).toEqual({
      generation: 'bench1-doom-engines',
      version: 'hunyuan2mv',
      side: 'three-quarter',
    });
  });
});
