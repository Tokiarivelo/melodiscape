import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from '@/lib/api-error';
import type { ChibiGalleryApi, Generation } from '../api/chibi-gallery.api';
import { ChibiGalleryPage } from './ChibiGalleryPage';

const viewer = { show: vi.fn(async () => true), setSide: vi.fn(), triangles: vi.fn(() => 1234), dispose: vi.fn() };
vi.mock('@/xr/chibi-viewer', () => ({ createChibiViewer: () => viewer }));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

function generation(number: number, over: Partial<Generation> = {}): Generation {
  return {
    id: `gen${number}`,
    number,
    title: `Figure <b>${number}</b>`,
    date: '2026-12-14',
    method: 'TripoSR',
    rights: 'Private likeness',
    summary: '',
    filesAvailable: true,
    versions: [
      { id: 'raw', label: 'Raw', note: '', modelUrl: `/api/admin/chibi/gen${number}/raw/raw.glb`, yaw: 0, images: [], metrics: [] },
      {
        id: 'v2',
        label: 'v2',
        note: 'Tighter cloth window.',
        modelUrl: `/api/admin/chibi/gen${number}/v2/boy.glb`,
        yaw: -90,
        images: [{ url: `/api/admin/chibi/gen${number}/v2/compare.png`, caption: 'Sheet vs model' }],
        metrics: [{ label: 'IoU', value: '0.891' }],
      },
    ],
    ...over,
  };
}

const fakeApi = (generations: Generation[]): ChibiGalleryApi => ({ load: vi.fn(async () => ({ generations })) });

describe('ChibiGalleryPage', () => {
  it('opens the latest generation and version, shows text as text and loads its model', async () => {
    const old = generation(7, { filesAvailable: false, versions: [] });
    const { container } = render(<ChibiGalleryPage api={fakeApi([old, generation(8)])} />);
    expect(await screen.findByRole('heading', { name: 'Generation 8 — Figure <b>8</b>' })).toBeTruthy();
    expect(container.querySelector('h2 b')).toBeNull();
    expect(screen.getByText('0.891')).toBeTruthy();
    expect(screen.getByRole('img', { name: 'Sheet vs model' }).getAttribute('src')).toBe('/api/admin/chibi/gen8/v2/compare.png');
    await waitFor(() => expect(viewer.show).toHaveBeenCalledWith('/api/admin/chibi/gen8/v2/boy.glb', -90));
    expect(await screen.findByText(/^1\D?234$/)).toBeTruthy();
    expect(screen.getByText('No files')).toBeTruthy();
  });

  it('switches version, view and generation', async () => {
    render(<ChibiGalleryPage api={fakeApi([generation(7, { filesAvailable: false, versions: [] }), generation(8)])} />);
    fireEvent.click(await screen.findByRole('radio', { name: 'Raw' }));
    await waitFor(() => expect(viewer.show).toHaveBeenCalledWith('/api/admin/chibi/gen8/raw/raw.glb', 0));
    fireEvent.click(screen.getByRole('radio', { name: 'Back' }));
    await waitFor(() => expect(viewer.setSide).toHaveBeenCalledWith('back'));
    fireEvent.click(screen.getByRole('button', { name: /Figure <b>7<\/b>/ }));
    expect(await screen.findByText(/not on this server/)).toBeTruthy();
  });

  it('shows the API error (404 for a non-moderator) as an alert', async () => {
    const api: ChibiGalleryApi = { load: vi.fn(async () => Promise.reject(new ApiError('NOT_FOUND', 404))) };
    render(<ChibiGalleryPage api={api} />);
    expect((await screen.findByRole('alert')).textContent).toBe('This page does not exist.');
  });
});
