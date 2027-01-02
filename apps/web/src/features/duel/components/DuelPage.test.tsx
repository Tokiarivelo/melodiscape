import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { FACTS } from '@/engine/duel/fight.fixture';
import { TIP_STAYS_S } from '../consts/duel.consts';
import { useChoices } from '../store/choices.store';
import { DuelPage } from './DuelPage';

const stage = vi.hoisted(() => ({ load: vi.fn(), run: vi.fn(), still: vi.fn(), reserve: vi.fn(), dispose: vi.fn() }));
const createFightStage = vi.hoisted(() => vi.fn(() => stage));
vi.mock('@/xr/fight/fight-stage', () => ({ createFightStage }));
const cast = vi.hoisted(() => ({ current: { status: 'ready', members: [] as unknown[], retry: vi.fn() } }));
vi.mock('@/features/making', () => ({ useCast: () => cast.current, shortName: ({ title }: { title: string }) => title.split(',')[0] }));
const songs = vi.hoisted(() => ({ loadDemoBuffer: vi.fn(), loadProjectAudio: vi.fn() }));
vi.mock('@/features/player', () => songs);
vi.mock('@/features/queue', () => ({ useQueue: () => ({ current: { id: 'mine', title: 'My song' }, history: [] }) }));
const calm = vi.hoisted(() => ({ current: false }));
vi.mock('@/features/theme', () => ({ useReducedMotion: () => calm.current }));

const member = (id: string, title: string, fight = true) => ({ id, title, modelUrl: `/${id}/full.glb`, yaw: 0, detailUrl: null, placeUrl: `/${id}/set.glb`, fightUrl: fight ? `/${id}/fight.glb` : null, movesUrl: fight ? `/${id}/moves.glb` : null, portraitUrl: null });
const facts = [FACTS, FACTS];
const press = (name: string): void => void fireEvent.click(screen.getByRole('button', { name }));
/** What the stage would show now: the state the page gives it. */
const shown = (): { fighters: { move: string }[] } => stage.run.mock.lastCall![0]();

beforeEach(() => {
  localStorage.clear();
  useChoices.setState({ mode: 'computer', level: 'easy', mine: null, theirs: 'random', place: null, music: 'none', muted: false, dummy: 'stand', done: [] });
  calm.current = false;
  cast.current = { status: 'ready', members: [member('ondin', 'Ondin, the keeper'), member('jiro', 'Jiro', false), member('feo', 'Feo, headphones')], retry: vi.fn() };
  stage.load.mockResolvedValue(facts);
  songs.loadDemoBuffer.mockResolvedValue(null);
});
afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});
/** What was drawn also listens: on a busy computer a key came before its listener. */
const settled = (): Promise<void> => act(async () => {});
const begin = async (name = 'Fight'): Promise<void> => {
  render(<DuelPage />);
  await waitFor(() => expect((screen.getByRole('button', { name }) as HTMLButtonElement).disabled).toBe(false));
  press(name);
  await screen.findByRole('button', { name: 'Pause' });
  await settled();
};

describe('DuelPage', () => {
  it('puts the two who have a light version on the stage and shows what they can do', async () => {
    render(<DuelPage />);
    await waitFor(() => expect(stage.run).toHaveBeenCalled());
    expect(stage.load).toHaveBeenCalledWith([expect.objectContaining({ url: '/ondin/fight.glb', moves: '/ondin/moves.glb' }), expect.objectContaining({ url: '/feo/fight.glb' })], '/ondin/set.glb');
    expect(screen.getByRole('img', { name: /Ondin and Feo/ })).toBeTruthy();
    press('Stop the demonstration');
    await waitFor(() => expect(stage.still).toHaveBeenCalled());
  });

  it('changes the fighter and the place', async () => {
    render(<DuelPage />);
    fireEvent.click(within(await screen.findByRole('radiogroup', { name: 'Your fighter' })).getByRole('radio', { name: 'Feo' }));
    await waitFor(() => expect(stage.load).toHaveBeenLastCalledWith([expect.objectContaining({ url: '/feo/fight.glb' }), expect.objectContaining({ url: '/ondin/fight.glb' })], '/ondin/set.glb'));
    const places = within(screen.getByRole('radiogroup', { name: 'Place of the duel' }));
    expect(places.getByRole('radio', { name: 'Home of Ondin' }).getAttribute('aria-checked')).toBe('true');
    expect(places.getByRole('radio', { name: 'Home of Feo' }).querySelector('img')!.getAttribute('src')).toBe('/duel/places/feo.webp');
    fireEvent.click(places.getByRole('radio', { name: 'Home of Feo' }));
    await waitFor(() => expect(stage.load).toHaveBeenLastCalledWith(expect.anything(), '/feo/set.glb'));
    expect(useChoices.getState().place).toBe('feo');
  });

  it('tells a combo of our fighter with its buttons while one chooses, and another when it is asked', async () => {
    useChoices.setState({ done: ['plain'] });
    render(<DuelPage />);
    const tip = await screen.findByRole('region', { name: 'Combo tip' });
    const name = (): string => tip.querySelector('strong')!.textContent!;
    expect(tip.querySelectorAll('kbd').length).toBeGreaterThan(1);
    expect(tip.textContent).toMatch(/easy/);
    const first = name();
    // Done already: not the one to begin with.
    expect(first).not.toBe('One, two, three');
    fireEvent.click(within(tip).getByRole('button', { name: 'Next combo' }));
    expect(name()).not.toBe(first);
    await waitFor(() => expect((screen.getByRole('button', { name: 'Fight' }) as HTMLButtonElement).disabled).toBe(false));
    press('Fight');
    await screen.findByRole('button', { name: 'Pause' });
    expect(screen.queryByRole('region', { name: 'Combo tip' })).toBeNull();
  });

  it('turns the tips by itself, until somebody reads one or asked for calm', async () => {
    vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] });
    try {
      render(<DuelPage />);
      const tip = await screen.findByRole('region', { name: 'Combo tip' });
      await settled();
      const name = (): string => tip.querySelector('strong')!.textContent!;
      const first = name();
      act(() => void vi.advanceTimersByTime(TIP_STAYS_S * 1000));
      const second = name();
      expect(second).not.toBe(first);
      fireEvent.pointerEnter(tip);
      act(() => void vi.advanceTimersByTime(5 * TIP_STAYS_S * 1000));
      expect(name()).toBe(second);
      cleanup();
      calm.current = true;
      render(<DuelPage />);
      const still = await screen.findByRole('region', { name: 'Combo tip' });
      await settled();
      const said = still.textContent;
      act(() => void vi.advanceTimersByTime(5 * TIP_STAYS_S * 1000));
      expect(still.textContent).toBe(said);
    } finally {
      vi.useRealTimers();
    }
  });

  it('lets the player choose the opponent, or leaves it to chance, which draws somebody else each time', async () => {
    cast.current = { ...cast.current, members: ['ondin', 'feo', 'jiro', 'fanilo'].map((id) => member(id, id)) };
    render(<DuelPage />);
    const opponents = within(await screen.findByRole('radiogroup', { name: 'Opponent' }));
    expect(opponents.getAllByRole('radio')).toHaveLength(5);
    expect(opponents.getByRole('radio', { name: 'Random' }).getAttribute('aria-checked')).toBe('true');
    const there = (): string => stage.load.mock.lastCall![0][1].id;
    await waitFor(() => expect(stage.load).toHaveBeenCalled());
    expect(there()).not.toBe('ondin');
    fireEvent.click(opponents.getByRole('radio', { name: 'jiro' }));
    await waitFor(() => expect(there()).toBe('jiro'));
    expect(useChoices.getState().theirs).toBe('jiro');
    // The same one on both sides is allowed when it is asked for.
    fireEvent.click(opponents.getByRole('radio', { name: 'ondin' }));
    await waitFor(() => expect(there()).toBe('ondin'));
    fireEvent.click(opponents.getByRole('radio', { name: 'Random' }));
    await waitFor(() => expect(there()).not.toBe('ondin'));
  });

  it('starts a fight, pauses it with Escape, and goes back to the menu', async () => {
    await begin();
    expect(screen.queryByRole('region', { name: 'Menu' })).toBeNull();
    expect(screen.getAllByRole('meter', { name: /Health/ })).toHaveLength(2);
    expect(shown().fighters).toHaveLength(2);
    fireEvent.keyDown(window, { code: 'Escape' });
    expect(await screen.findByRole('button', { name: 'Resume' })).toBeTruthy();
    press('Resume');
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Resume' })).toBeNull());
    fireEvent.keyDown(window, { code: 'Escape' });
    fireEvent.click(await screen.findByRole('button', { name: 'Menu' }));
    expect(await screen.findByRole('button', { name: 'Fight' })).toBeTruthy();
  });

  it('pauses by itself when the page is hidden', async () => {
    await begin();
    const hidden = vi.spyOn(document, 'hidden', 'get').mockReturnValue(true);
    fireEvent(document, new Event('visibilitychange'));
    expect(await screen.findByRole('button', { name: 'Resume' })).toBeTruthy();
    hidden.mockRestore();
  });

  it('trains without a time limit, against somebody who does what is asked', async () => {
    useChoices.setState({ mode: 'training' });
    await begin('Train');
    expect(screen.getByText('∞')).toBeTruthy();
    press('Pause');
    fireEvent.click(await screen.findByRole('radio', { name: 'Guards' }));
    expect(useChoices.getState().dummy).toBe('guard');
  });

  it('lists every combo and every blow in training, shows the one that is chosen, and keeps what was done', async () => {
    useChoices.setState({ mode: 'training', done: ['plain'] });
    await begin('Train');
    press('Pause');
    expect(await screen.findByText('Combos')).toBeTruthy();
    expect(screen.getByRole('button', { name: /One, two, three.*Done/ })).toBeTruthy();
    expect(screen.getByText('Skyward punch')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /Three fists/ }));
    const lesson = await screen.findByRole('region', { name: 'Combos' });
    expect(within(lesson).getByRole('status').textContent).toMatch(/Three fists.*Watch/);
    expect(within(lesson).getAllByRole('listitem')).toHaveLength(3);
    press('Next combo');
    expect(within(lesson).getByRole('status').textContent).toMatch(/Your turn/);
    press('Stop learning');
    expect(screen.queryByRole('region', { name: 'Combos' })).toBeNull();
    useChoices.getState().did('fists');
    useChoices.getState().did('fists');
    expect(useChoices.getState().done).toEqual(['plain', 'fists']);
  });

  it('lets the player choose how the computer fights', async () => {
    render(<DuelPage />);
    fireEvent.change(await screen.findByRole('combobox', { name: 'Way of fighting' }), { target: { value: 'grapple' } });
    expect(useChoices.getState().temper).toBe('grapple');
  });

  it('fights without a song when it cannot be loaded', async () => {
    useChoices.setState({ music: 'mine' });
    songs.loadProjectAudio.mockRejectedValue(new Error('gone'));
    await begin();
    expect(songs.loadProjectAudio).toHaveBeenCalledWith('mine');
  });

  it('waits for the user when motion is reduced, and shows only the moment that is asked for', async () => {
    calm.current = true;
    const { unmount } = render(<DuelPage />);
    expect(await screen.findByRole('button', { name: 'Play the demonstration' })).toBeTruthy();
    expect(stage.run).not.toHaveBeenCalled();
    unmount();
    calm.current = false;
    render(<DuelPage at={6} grade="weak" />);
    expect(await screen.findByRole('button', { name: 'Play the demonstration' })).toBeTruthy();
    expect(createFightStage).toHaveBeenLastCalledWith(expect.anything(), { grade: 'weak' });
    expect(stage.run).not.toHaveBeenCalled();
    expect(screen.queryByRole('region', { name: 'Menu' })).toBeNull();
  });

  it('says what is missing and tries again', async () => {
    stage.load.mockResolvedValueOnce(null);
    render(<DuelPage />);
    expect((await screen.findByRole('alert')).textContent).toContain('could not be loaded');
    press('Try again');
    await waitFor(() => expect(stage.run).toHaveBeenCalled());
    cleanup();
    cast.current = { ...cast.current, members: [member('ondin', 'Ondin')] };
    render(<DuelPage />);
    expect((await screen.findByRole('alert')).textContent).toContain('needs two fighters');
  });

  it('gives the stage back when the page is left', async () => {
    const { unmount } = render(<DuelPage />);
    await waitFor(() => expect(stage.run).toHaveBeenCalled());
    unmount();
    expect(stage.dispose).toHaveBeenCalled();
  });
});
