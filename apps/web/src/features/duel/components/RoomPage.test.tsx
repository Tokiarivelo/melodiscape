import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { FACTS } from '@/engine/duel/fight.fixture';
import { ApiError } from '@/lib/api-error';
import type { RoomSeen } from '../lib/net/room';
import { useChoices } from '../store/choices.store';
import { RoomPage } from './RoomPage';

const stage = vi.hoisted(() => ({ load: vi.fn(), run: vi.fn(), still: vi.fn(), reserve: vi.fn(), dispose: vi.fn() }));
vi.mock('@/xr/fight/fight-stage', () => ({ createFightStage: () => stage }));
const member = (id: string, title: string) => ({ id, title, modelUrl: '', yaw: 0, detailUrl: null, placeUrl: `/${id}/set.glb`, fightUrl: `/${id}/fight.glb`, movesUrl: `/${id}/moves.glb`, portraitUrl: null });
const cast = vi.hoisted(() => ({ members: [] as unknown[] }));
vi.mock('@/features/making', () => ({ useCast: () => ({ status: 'ready', members: cast.members, retry: vi.fn() }), shortName: ({ title }: { title: string }) => title }));
vi.mock('@/features/player', () => ({ loadDemoBuffer: vi.fn().mockResolvedValue(null), loadProjectAudio: vi.fn() }));
vi.mock('@/features/theme', () => ({ useReducedMotion: () => false }));
const push = vi.hoisted(() => vi.fn());
vi.mock('next/navigation', () => ({ useRouter: () => ({ push }) }));
vi.mock('@/lib/catalog-api', () => ({ listCatalogSongs: () => Promise.resolve([{ projectId: 'waltz', title: 'A waltz' }]) }));
const api = vi.hoisted(() => ({ openRoom: vi.fn(), joinRoom: vi.fn() }));
vi.mock('../api/rooms.api', () => api);

/** A room whose other side is this test. */
const rooms = vi.hoisted(() => ({ all: [] as unknown[] }));
class FakeRoom {
  view: RoomSeen;
  private readonly listeners = new Set<() => void>();
  readonly side: 0 | 1;
  choose = vi.fn();
  relay = vi.fn();
  ready = vi.fn();
  play = vi.fn();
  send = vi.fn();
  finish = vi.fn();
  giveUp = vi.fn();
  clear = vi.fn();
  leave = vi.fn();
  close = vi.fn();
  constructor(seat: { side: number }, first: { fighter: string; deal: RoomSeen['deal'] }) {
    this.side = seat.side as 0 | 1;
    this.view = { line: 'open', other: 'away', path: null, through: 'auto', trip: null, back: 0, versions: false, mine: first.fighter, theirs: null, deal: seat.side === 0 ? first.deal : null, ready: { mine: false, theirs: false }, start: null, playing: false, verdict: null, silent: 0 };
    rooms.all.push(this);
  }
  seen = (): RoomSeen => this.view;
  subscribe = (listener: () => void): (() => void) => (this.listeners.add(listener), () => this.listeners.delete(listener));
  tell(next: Partial<RoomSeen>): void {
    act(() => {
      this.view = { ...this.view, ...next };
      this.listeners.forEach((l) => l());
    });
  }
}
vi.mock('../lib/net/room', () => ({ Room: vi.fn(function (seat: { side: number }, first: { fighter: string; deal: RoomSeen['deal'] }) { return new FakeRoom(seat, first); }) }));
const room = (): FakeRoom => rooms.all.at(-1) as FakeRoom;

const seat = (side: 0 | 1, iceServers: unknown[] = []) => ({ room: 'abc', side, token: 'secret', iceServers, closesAt: new Date(Date.now() + 3600_000).toISOString() });
const press = (name: string): void => void fireEvent.click(screen.getByRole('button', { name }));
beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  rooms.all.length = 0;
  cast.members = [member('ondin', 'Ondin'), member('feo', 'Feo')];
  useChoices.setState({ mine: null, place: null, muted: false });
  stage.load.mockResolvedValue([FACTS, FACTS]);
  api.openRoom.mockResolvedValue(seat(0));
  api.joinRoom.mockResolvedValue(seat(1));
  window.history.replaceState(null, '', '/duel/room');
});
afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});
const host = async (): Promise<void> => {
  render(<RoomPage id={null} />);
  fireEvent.click(await screen.findByRole('button', { name: 'Make a room' }));
  await screen.findByRole('button', { name: 'I am ready' });
};
const meet = (): void => room().tell({ other: 'here', trip: 40, path: 'direct', theirs: 'feo' });

describe('RoomPage', () => {
  it('says that addresses are seen before anybody is told anything, then gives the link without the token', async () => {
    render(<RoomPage id={null} />);
    expect((await screen.findByRole('region', { name: 'Duel online' })).textContent).toContain('internet address');
    expect(api.openRoom).not.toHaveBeenCalled();
    press('Make a room');
    const link = (await screen.findByRole('textbox', { name: 'Link of the room' })) as HTMLInputElement;
    expect(link.value).toMatch(/\/duel\/room\?id=abc$/);
    expect(document.body.innerHTML).not.toContain('secret');
    expect(window.location.search).toBe('?id=abc');
  });

  it('enters by a link at a press, and says when it is too late', async () => {
    api.joinRoom.mockRejectedValueOnce(new ApiError('DUEL_ROOM_FULL', 409));
    render(<RoomPage id="abc" />);
    fireEvent.click(await screen.findByRole('button', { name: 'Join the room' }));
    expect((await screen.findByRole('alert')).textContent).toContain('Two players');
    press('Join the room');
    expect(await screen.findByRole('button', { name: 'I am ready' })).toBeTruthy();
    expect(room().side).toBe(1);
    // Nothing was ever chosen here: not the fighter of the one who invites.
    expect(room().seen().mine).toBe('feo');
    room().tell({ other: 'here', theirs: 'ondin', deal: { place: 'feo', music: 'waltz' } });
    expect(await screen.findByText('A waltz')).toBeTruthy();
    expect(screen.queryByRole('combobox')).toBeNull();
    // The place is the other one's to choose: it is told, not offered.
    expect(screen.queryByRole('radiogroup', { name: 'Place of the duel' })).toBeNull();
    expect(screen.getByText('Home of Feo')).toBeTruthy();
  });

  it('comes back to its place when the page is loaded again', async () => {
    await host();
    cleanup();
    render(<RoomPage id="abc" />);
    expect(await screen.findByRole('button', { name: 'I am ready' })).toBeTruthy();
    expect(api.joinRoom).not.toHaveBeenCalled();
  });

  it('shows the line, lets the maker choose, and is ready only when the other one is there', async () => {
    await host();
    const ready = (): HTMLButtonElement => screen.getByRole('button', { name: 'I am ready' }) as HTMLButtonElement;
    expect(ready().disabled).toBe(true);
    meet();
    await waitFor(() => expect(ready().disabled).toBe(false));
    expect(screen.getByRole('status').textContent).toContain('Good line, 40 ms · direct');
    fireEvent.change(screen.getByRole('combobox', { name: /Song/ }), { target: { value: 'waltz' } });
    expect(room().choose).toHaveBeenLastCalledWith({ fighter: undefined, deal: { place: 'ondin', music: 'waltz' } });
    fireEvent.click(within(screen.getByRole('radiogroup', { name: 'Place of the duel' })).getByRole('radio', { name: 'Home of Feo' }));
    expect(room().choose).toHaveBeenLastCalledWith({ fighter: undefined, deal: { place: 'feo', music: 'demo' } });
    expect(screen.getByRole('region', { name: 'Combo tip' }).querySelectorAll('kbd').length).toBeGreaterThan(1);
    fireEvent.click(within(screen.getByRole('radiogroup', { name: 'Your fighter' })).getByRole('radio', { name: 'Feo' }));
    expect(room().choose).toHaveBeenLastCalledWith({ fighter: 'feo', deal: undefined });
    press('I am ready');
    await waitFor(() => expect(room().ready).toHaveBeenCalledWith({ length: expect.any(Number), intro: expect.any(Number), sum: expect.any(Number) }));
  });

  it('offers a relay only when there are two', async () => {
    await host();
    expect(screen.queryByRole('radiogroup', { name: 'Relay' })).toBeNull();
    cleanup();
    sessionStorage.clear();
    api.openRoom.mockResolvedValue(seat(0, [{ by: 'own', urls: ['turn:a'] }, { by: 'cloudflare', urls: ['turn:b'] }]));
    await host();
    fireEvent.click(within(screen.getByRole('radiogroup', { name: 'Relay' })).getByRole('radio', { name: 'Cloudflare' }));
    expect(room().relay).toHaveBeenCalledWith('cloudflare');
  });

  const fight = async (): Promise<void> => {
    await host();
    meet();
    await waitFor(() => expect((screen.getByRole('button', { name: 'I am ready' }) as HTMLButtonElement).disabled).toBe(false));
    press('I am ready');
    await waitFor(() => expect(room().ready).toHaveBeenCalled());
    room().tell({ start: { n: 1, length: 3600, intro: 0, sum: 1 }, playing: true });
    await screen.findByTestId('duel-hud');
  };

  it('fights without a pause: the menu lies over a fight that goes on, also when the page is hidden', async () => {
    await fight();
    expect(screen.getByRole('region', { name: 'Ondin (you)' })).toBeTruthy();
    expect(room().play).toHaveBeenCalledWith(expect.objectContaining({ apart: false }));
    const hidden = vi.spyOn(document, 'hidden', 'get').mockReturnValue(true);
    fireEvent(document, new Event('visibilitychange'));
    hidden.mockRestore();
    expect(screen.queryByRole('dialog')).toBeNull();
    fireEvent.keyDown(window, { code: 'Escape' });
    expect((await screen.findByRole('dialog', { name: 'Menu' })).textContent).toContain('goes on');
    const now = vi.spyOn(performance, 'now');
    const from = performance.now();
    for (let i = 0; i < 5; i++) {
      now.mockReturnValue(from + (i * 1000) / 60);
      act(() => void stage.run.mock.lastCall![0]());
    }
    now.mockRestore();
    expect(room().send).toHaveBeenCalledWith(1, expect.any(Uint8Array));
    press('Give up');
    expect(room().giveUp).toHaveBeenCalled();
  });

  it('counts down when the other one is silent, then says who won and starts again', async () => {
    await fight();
    room().tell({ silent: 4 });
    expect(screen.getByRole('status').textContent).toContain('6 s left');
    room().tell({ silent: 0, playing: false, verdict: 'they-left', other: 'away' });
    const end = await screen.findByRole('dialog', { name: 'The other player left: you win!' });
    expect((within(end).getByRole('button', { name: 'Rematch' }) as HTMLButtonElement).disabled).toBe(true);
    room().tell({ other: 'here', ready: { mine: false, theirs: true } });
    expect(end.textContent).toContain('wants a rematch');
    press('Rematch');
    await waitFor(() => expect(room().ready).toHaveBeenLastCalledWith(expect.objectContaining({ intro: 0 })));
    press('Leave');
    expect(room().leave).toHaveBeenCalled();
    expect(push).toHaveBeenCalledWith('/duel');
  });

  it('says that a room is over and makes another', async () => {
    await host();
    room().tell({ line: 'gone' });
    expect((await screen.findByRole('status')).textContent).toBe('This room is closed.');
    press('Make a new room');
    await waitFor(() => expect(api.openRoom).toHaveBeenCalledTimes(2));
  });
});
