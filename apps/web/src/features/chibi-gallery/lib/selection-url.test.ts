import { afterEach, describe, expect, it } from 'vitest';
import { readSelection, selectionSearch, writeSelectionToUrl } from './selection-url';

afterEach(() => window.history.replaceState(null, '', '/'));

describe('chibi selection in the address', () => {
  it('reads gen, version, view and rival; drops an unknown view and empty values', () => {
    expect(readSelection('?gen=gen4-doom-ai&version=final&view=back&rival=gen3')).toEqual({
      generation: 'gen4-doom-ai',
      version: 'final',
      side: 'back',
      rival: 'gen3',
    });
    expect(readSelection('?gen=&view=top')).toEqual({ generation: null, version: null, side: null, rival: null });
  });

  it('writes the selection, keeps other parameters and drops null values', () => {
    expect(selectionSearch('?embed=pico&version=old', { generation: 'g1', version: null, side: 'side', rival: 'none' })).toBe(
      '?embed=pico&gen=g1&view=side&rival=none',
    );
    expect(selectionSearch('?gen=g1', { generation: null, version: null, side: null, rival: null })).toBe('');
  });

  it('round-trips through the browser address without navigating', () => {
    window.history.replaceState(null, '', '/chibi#top');
    writeSelectionToUrl({ generation: 'bench1-doom-engines', version: 'hunyuan2mv', side: 'three-quarter', rival: null });
    expect(window.location.pathname).toBe('/chibi');
    expect(window.location.hash).toBe('#top');
    expect(readSelection(window.location.search)).toEqual({
      generation: 'bench1-doom-engines',
      version: 'hunyuan2mv',
      side: 'three-quarter',
      rival: null,
    });
  });
});
