// 18-music-forge task 9.3.
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { I18nProvider } from '@/i18n';
import { ApiError } from '@/lib/api-error';
import type { ForgedObject } from '../api/forge.api';
import type { CollectionApi } from '../hooks/use-collection';
import { CollectionPage } from './CollectionPage';

afterEach(cleanup);

const item = (id: string, title: string): ForgedObject => ({
  id,
  objectId: 'lighthouse',
  family: 'build',
  title,
  rim: '#58f0a0',
  blockMaterial: 'stone',
  seed: 1,
  songId: null,
  songTitle: 'Neon Nocturne',
  createdAt: '2026-12-09T10:00:00+00:00',
});

const api = (over: Partial<CollectionApi> = {}): CollectionApi => ({
  list: vi.fn().mockResolvedValue({ items: [item('a', 'A Light Kept'), item('b', 'Second')] }),
  remove: vi.fn().mockResolvedValue(undefined),
  ...over,
});

describe('CollectionPage', () => {
  it('lists kept objects with a replay link and removes one', async () => {
    const fake = api();
    render(<CollectionPage api={fake} />);
    expect(await screen.findByRole('heading', { name: 'A Light Kept' })).toBeTruthy();
    const replay = screen.getAllByRole('link', { name: 'Replay' })[0]!;
    expect(replay.getAttribute('href')).toBe('/forge?object=lighthouse');
    // task 11.2: a kept object can stand in a world
    const place = screen.getByRole('link', { name: 'Place A Light Kept in a world' });
    expect(place.getAttribute('href')).toBe('/editor?from=rustic-village&place=forge_lighthouse');
    fireEvent.click(screen.getByRole('button', { name: 'Remove A Light Kept from my collection' }));
    await waitFor(() => expect(screen.queryByRole('heading', { name: 'A Light Kept' })).toBeNull());
    expect(fake.remove).toHaveBeenCalledWith('a');
    expect(screen.getByRole('heading', { name: 'Second' })).toBeTruthy();
  });

  it('shows the empty state', async () => {
    render(<CollectionPage api={api({ list: vi.fn().mockResolvedValue({ items: [] }) })} />);
    expect(await screen.findByText(/Nothing kept yet/)).toBeTruthy();
  });

  it('asks to sign in on 401 and offers a retry on other errors', async () => {
    render(<CollectionPage api={api({ list: vi.fn().mockRejectedValue(new ApiError('AUTH_REQUIRED', 401)) })} />);
    expect(await screen.findByRole('link', { name: 'Sign in' })).toBeTruthy();
    cleanup();
    const list = vi.fn().mockRejectedValueOnce(new ApiError('NETWORK', 0)).mockResolvedValue({ items: [] });
    render(
      <I18nProvider locale="fr">
        <CollectionPage api={api({ list })} />
      </I18nProvider>,
    );
    expect((await screen.findByRole('alert')).textContent).toContain('injoignable');
    fireEvent.click(screen.getByRole('button', { name: 'Réessayer' }));
    expect(await screen.findByText(/Rien de gardé/)).toBeTruthy();
  });
});
