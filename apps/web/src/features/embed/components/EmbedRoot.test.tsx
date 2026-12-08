import { render } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { EmbedRoot } from './EmbedRoot';

describe('EmbedRoot', () => {
  afterEach(() => {
    window.sessionStorage.clear();
    window.history.replaceState(null, '', '/');
    delete document.documentElement.dataset.embed;
  });

  it('marks <html> inside the PICO window', () => {
    window.history.replaceState(null, '', '/play/demo?embed=pico');
    render(<EmbedRoot />);
    expect(document.documentElement.dataset.embed).toBe('pico');
  });

  it('leaves <html> alone in a browser', () => {
    render(<EmbedRoot />);
    expect(document.documentElement.dataset.embed).toBeUndefined();
  });
});
