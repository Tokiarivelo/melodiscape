import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from '@/lib/api-error';
import type { SessionApi } from '@/features/auth';
import type { ChibiGalleryApi, Generation } from '../api/chibi-gallery.api';
import type { ChibiMove } from '@/xr/chibi-viewer';
import { ChibiGalleryPage } from './ChibiGalleryPage';

const viewer = { show: vi.fn(async () => true), setSide: vi.fn(), setRival: vi.fn(async () => true), triangles: vi.fn(() => 1234), moves: vi.fn((): ChibiMove[] => []), play: vi.fn(), dress: vi.fn<(request: unknown) => Promise<boolean>>(async () => true), setCinema: vi.fn(), setTwos: vi.fn(), setPlace: vi.fn(() => Promise.resolve(true)), dispose: vi.fn() };
let lost: (() => void) | undefined;
vi.mock('@/xr/chibi-viewer', () => ({ createChibiViewer: (_: unknown, options: { onCinemaLost?(): void }) => ((lost = options.onCinemaLost), viewer) }));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
  window.history.replaceState(null, '', '/');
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
      { id: 'raw', label: 'Raw', note: '', modelUrl: `/api/admin/chibi/gen${number}/raw/raw.glb`, yaw: 0, images: [], metrics: [], wearUrl: null, detailUrl: null, placeUrl: null, fightUrl: null, movesUrl: null },
      {
        id: 'v2',
        label: 'v2',
        note: 'Tighter cloth window.',
        modelUrl: `/api/admin/chibi/gen${number}/v2/boy.glb`,
        yaw: -90,
        images: [{ url: `/api/admin/chibi/gen${number}/v2/compare.png`, caption: 'Sheet vs model' }],
        metrics: [{ label: 'IoU', value: '0.891' }],
        wearUrl: null,
        detailUrl: null, placeUrl: null, fightUrl: null, movesUrl: null,
      },
    ],
    ...over,
  };
}

const session = (signedIn: boolean, moderator = signedIn): SessionApi => ({
  getSession: vi.fn(async () =>
    signedIn ? { user: { id: 'u1', email: 'mod@example.com', displayName: 'Mod' }, moderator: moderator || null } : { user: null, moderator: null },
  ),
  signOut: vi.fn(async () => undefined),
});
const MOD = session(true);

const fakeApi = (generations: Generation[]): ChibiGalleryApi => ({ load: vi.fn(async () => ({ generations })) });

describe('ChibiGalleryPage', () => {
  it('opens the latest generation and version, shows text as text and loads its model', async () => {
    const old = generation(7, { filesAvailable: false, versions: [] });
    const { container } = render(<ChibiGalleryPage api={fakeApi([old, generation(8)])} sessionApi={MOD} />);
    expect(await screen.findByRole('heading', { name: 'Generation 8 — Figure <b>8</b>' })).toBeTruthy();
    expect(container.querySelector('h2 b')).toBeNull();
    expect(screen.getByText('0.891')).toBeTruthy();
    expect(screen.getByRole('img', { name: 'Sheet vs model' }).getAttribute('src')).toBe('/api/admin/chibi/gen8/v2/compare.png');
    await waitFor(() => expect(viewer.show).toHaveBeenCalledWith('/api/admin/chibi/gen8/v2/boy.glb', -90, null));
    expect(await screen.findByText(/^1\D?234$/)).toBeTruthy();
    expect(screen.getByText('No files')).toBeTruthy();
  });

  it('turns the cinema mode on with the detail of the figure, and says when the device gave it up', async () => {
    const [version] = generation(8).versions;
    render(<ChibiGalleryPage api={fakeApi([generation(8, { versions: [{ ...version!, id: 'anim', detailUrl: '/d.glb', wearUrl: '/w.glb' }] })])} sessionApi={MOD} />);
    const button = await screen.findByRole('button', { name: 'Cinema' });
    expect(button.getAttribute('aria-pressed')).toBe('false');
    expect(screen.queryByRole('button', { name: 'Anime pace' })).toBeNull();
    await waitFor(() => expect(viewer.show).toHaveBeenCalledWith(expect.any(String), 0, '/d.glb'));
    fireEvent.click(button);
    expect(viewer.setCinema).toHaveBeenLastCalledWith(true);
    fireEvent.click(screen.getByRole('button', { name: 'Anime pace' }));
    expect(viewer.setTwos).toHaveBeenLastCalledWith(true);
    act(() => lost?.());
    expect(viewer.setCinema).toHaveBeenLastCalledWith(false);
    expect(screen.getByRole('status').textContent).toMatch(/too slow/);
  });

  it('shows the fight version of a figure in the same light, without its detail nor its wardrobe', async () => {
    const [version] = generation(8).versions;
    render(<ChibiGalleryPage api={fakeApi([generation(8, { versions: [{ ...version!, id: 'anim', detailUrl: '/d.glb', wearUrl: '/w.glb', fightUrl: '/fight.glb' }] })])} sessionApi={MOD} />);
    fireEvent.click(await screen.findByRole('button', { name: 'Fight version' }));
    await waitFor(() => expect(viewer.show).toHaveBeenLastCalledWith('/fight.glb', expect.any(Number), null));
    expect(screen.queryByText('Wardrobe')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Fight version' }));
    await waitFor(() => expect(viewer.show).toHaveBeenLastCalledWith(version!.modelUrl, expect.any(Number), '/d.glb'));
  });

  it('puts the figure in its own place, in another one, or in the plain studio', async () => {
    const animated = (n: number) => generation(n, { versions: [{ ...generation(n).versions[0]!, id: 'anim', placeUrl: `/set${n}.glb` }] });
    render(<ChibiGalleryPage api={fakeApi([animated(7), animated(8)])} sessionApi={MOD} />);
    const choice = await screen.findByRole('combobox', { name: 'Place' });
    await waitFor(() => expect(viewer.setPlace).toHaveBeenLastCalledWith('/set8.glb'));
    fireEvent.change(choice, { target: { value: 'gen7' } });
    expect(viewer.setPlace).toHaveBeenLastCalledWith('/set7.glb');
    fireEvent.change(choice, { target: { value: 'none' } });
    expect(viewer.setPlace).toHaveBeenLastCalledWith(null);
  });

  it('switches version, view and generation', async () => {
    render(<ChibiGalleryPage api={fakeApi([generation(7, { filesAvailable: false, versions: [] }), generation(8)])} sessionApi={MOD} />);
    fireEvent.click(await screen.findByRole('radio', { name: 'Raw' }));
    await waitFor(() => expect(viewer.show).toHaveBeenCalledWith('/api/admin/chibi/gen8/raw/raw.glb', 0, null));
    fireEvent.click(screen.getByRole('radio', { name: 'Back' }));
    await waitFor(() => expect(viewer.setSide).toHaveBeenCalledWith('back'));
    fireEvent.click(screen.getByRole('button', { name: /Figure <b>7<\/b>/ }));
    expect(await screen.findByText(/not on this server/)).toBeTruthy();
  });

  it('offers the moves of an animated figurine and plays the chosen one', async () => {
    const move = (name: string, kind: ChibiMove['kind'], title: string): ChibiMove => ({ name, kind, title, titleFr: title, seconds: 2 });
    viewer.moves.mockReturnValueOnce([move('idle', 'idle', 'Guard'), move('power_1', 'power', 'Spring tide'), move('power_2', 'power', 'Lighthouse')]);
    render(<ChibiGalleryPage api={fakeApi([generation(8)])} sessionApi={MOD} />);
    fireEvent.click(await screen.findByRole('button', { name: 'Power 2: Lighthouse' }));
    expect(viewer.play).toHaveBeenCalledWith('power_2');
    expect(screen.queryByRole('button', { name: /Guard/ })).toBeNull();
  });

  it('puts another animated figurine opposite, and nobody when asked', async () => {
    viewer.moves.mockReturnValue([{ name: 'combo', kind: 'attack', title: 'Combo', titleFr: 'Combo', seconds: 2 }]);
    const animated = (n: number) => generation(n, { versions: [{ id: 'anim', label: 'Animated', note: '', modelUrl: `/gen${n}.glb`, yaw: 0, images: [], metrics: [], wearUrl: null, detailUrl: null, placeUrl: null, fightUrl: null, movesUrl: null }] });
    render(<ChibiGalleryPage api={fakeApi([animated(7), animated(8)])} sessionApi={MOD} />);
    await waitFor(() => expect(viewer.setRival).toHaveBeenCalledWith('/gen7.glb', 0, null));
    fireEvent.change(screen.getByRole('combobox', { name: 'Opponent' }), { target: { value: 'none' } });
    await waitFor(() => expect(viewer.setRival).toHaveBeenLastCalledWith(null, 0, null));
    expect(window.location.search).toContain('rival=none');
    viewer.moves.mockReturnValue([]);
  });

  it('shows the API error (404) to a signed-in non-moderator, with no sign-in link', async () => {
    const api: ChibiGalleryApi = { load: vi.fn(async () => Promise.reject(new ApiError('NOT_FOUND', 404))) };
    render(<ChibiGalleryPage api={api} sessionApi={session(true, false)} />);
    expect((await screen.findByRole('alert')).textContent).toBe('This page does not exist.');
    expect(screen.queryByRole('link', { name: 'Sign in' })).toBeNull();
  });

  it('points a signed-out visitor to the sign-in page', async () => {
    const api: ChibiGalleryApi = { load: vi.fn(async () => Promise.reject(new ApiError('NOT_FOUND', 404))) };
    render(<ChibiGalleryPage api={api} sessionApi={session(false)} />);
    expect((await screen.findByRole('link', { name: 'Sign in' })).getAttribute('href')).toBe('/sign-in');
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('shows each figurine id and keeps every selection in the address', async () => {
    window.history.replaceState(null, '', '/chibi');
    render(<ChibiGalleryPage api={fakeApi([generation(7), generation(8)])} sessionApi={MOD} />);
    expect((await screen.findByText('gen8/v2')).getAttribute('data-chibi-id')).toBe('gen8/v2');
    expect(screen.getByText('gen7')).toBeTruthy();
    await waitFor(() => expect(window.location.search).toBe('?gen=gen8&version=v2&view=front'));
    fireEvent.click(screen.getByRole('radio', { name: 'Raw' }));
    await waitFor(() => expect(window.location.search).toBe('?gen=gen8&version=raw&view=front'));
    fireEvent.click(screen.getByRole('radio', { name: 'Back' }));
    await waitFor(() => expect(window.location.search).toBe('?gen=gen8&version=raw&view=back'));
    fireEvent.click(screen.getByRole('button', { name: /Figure <b>7<\/b>/ }));
    await waitFor(() => expect(window.location.search).toBe('?gen=gen7&version=v2&view=back'));
  });

  it('opens the generation, version and view named in the address, and falls back on unknown ids', async () => {
    window.history.replaceState(null, '', '/chibi?gen=gen7&version=raw&view=side');
    render(<ChibiGalleryPage api={fakeApi([generation(7), generation(8)])} sessionApi={MOD} />);
    expect(await screen.findByRole('heading', { name: 'Generation 7 — Figure <b>7</b>' })).toBeTruthy();
    await waitFor(() => expect(viewer.show).toHaveBeenCalledWith('/api/admin/chibi/gen7/raw/raw.glb', 0, null));
    await waitFor(() => expect(viewer.setSide).toHaveBeenCalledWith('side'));
    cleanup();
    window.history.replaceState(null, '', '/chibi?gen=nope&version=nope');
    render(<ChibiGalleryPage api={fakeApi([generation(7), generation(8)])} sessionApi={MOD} />);
    expect(await screen.findByRole('heading', { name: 'Generation 8 — Figure <b>8</b>' })).toBeTruthy();
    await waitFor(() => expect(window.location.search).toBe('?gen=gen8&version=v2&view=front'));
  });

  it('dresses the figure from the wardrobe, writes it in the address, and gives its clothes back', async () => {
    const move: ChibiMove = { name: 'idle', kind: 'idle', title: 'Guard', titleFr: 'Garde', seconds: 2 };
    viewer.moves.mockReturnValue([move]);
    const worn = (n: number, hat: string): Generation =>
      generation(n, { versions: [{ id: 'anim', label: 'Animated', note: '', modelUrl: `/m${n}.glb`, yaw: 0, images: [], metrics: [], wearUrl: `/w${n}.glb`, detailUrl: null, placeUrl: null, fightUrl: null, movesUrl: null, wearItems: [{ slot: 'hat', title: hat, titleFr: hat }] }] });
    render(<ChibiGalleryPage api={fakeApi([worn(1, 'Straw hat'), worn(2, 'Helmet')])} sessionApi={MOD} />);
    fireEvent.change(await screen.findByLabelText('Headgear'), { target: { value: 'gen1' } });
    await waitFor(() => expect(viewer.dress).toHaveBeenLastCalledWith({ own: '/w2.glb', hair: null, slots: { hat: { from: '/w1.glb', colour: null } } }));
    fireEvent.change(screen.getByLabelText('Colour: Headgear'), { target: { value: '#112233' } });
    await waitFor(() => expect(window.location.search).toContain('wear=hat.gen1.112233'));
    fireEvent.click(screen.getByRole('button', { name: 'Own clothes' }));
    await waitFor(() => expect(viewer.dress).toHaveBeenLastCalledWith(null));
    expect(window.location.search).not.toContain('wear=');
    viewer.moves.mockReturnValue([]);
  });
});
