import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { DuelPage } from './DuelPage';

const stage = vi.hoisted(() => ({ load: vi.fn(), run: vi.fn(), still: vi.fn(), dispose: vi.fn() }));
const createFightStage = vi.hoisted(() => vi.fn(() => stage));
vi.mock('@/xr/fight/fight-stage', () => ({ createFightStage }));
const cast = vi.hoisted(() => ({ current: { status: 'ready', members: [] as unknown[], retry: vi.fn() } }));
vi.mock('@/features/making', () => ({ useCast: () => cast.current, shortName: ({ title }: { title: string }) => title.split(',')[0] }));
const calm = vi.hoisted(() => ({ current: false }));
vi.mock('@/features/theme', () => ({ useReducedMotion: () => calm.current }));

const member = (id: string, title: string, fight = true) => ({ id, title, modelUrl: `/${id}/full.glb`, yaw: 0, detailUrl: null, placeUrl: `/${id}/set.glb`, fightUrl: fight ? `/${id}/fight.glb` : null, portraitUrl: null });
const facts = [{ moves: [] }, { moves: [] }];

beforeEach(() => {
  calm.current = false;
  cast.current = { status: 'ready', members: [member('ondin', 'Ondin, the keeper'), member('jiro', 'Jiro', false), member('feo', 'Feo, headphones')], retry: vi.fn() };
  stage.load.mockResolvedValue(facts);
});
afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

describe('DuelPage', () => {
  it('puts the two who have a light version on the stage and plays', async () => {
    render(<DuelPage />);
    await waitFor(() => expect(stage.run).toHaveBeenCalled());
    expect(stage.load).toHaveBeenCalledWith([expect.objectContaining({ url: '/ondin/fight.glb' }), expect.objectContaining({ url: '/feo/fight.glb' })], '/ondin/set.glb');
    expect(screen.getByRole('img', { name: /Ondin and Feo/ })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Pause' }));
    await waitFor(() => expect(stage.still).toHaveBeenCalled());
  });

  it('swaps the sides and changes the place', async () => {
    render(<DuelPage />);
    fireEvent.click(await screen.findByRole('button', { name: 'Swap sides' }));
    await waitFor(() => expect(stage.load).toHaveBeenLastCalledWith([expect.objectContaining({ url: '/feo/fight.glb' }), expect.objectContaining({ url: '/ondin/fight.glb' })], '/ondin/set.glb'));
    fireEvent.click(await screen.findByRole('radio', { name: 'Feo' }));
    await waitFor(() => expect(stage.load).toHaveBeenLastCalledWith(expect.anything(), '/feo/set.glb'));
  });

  it('waits for the user when motion is reduced, or when one moment is asked for', async () => {
    calm.current = true;
    const { unmount } = render(<DuelPage />);
    expect(await screen.findByRole('button', { name: 'Play the rehearsal' })).toBeTruthy();
    expect(stage.run).not.toHaveBeenCalled();
    unmount();
    calm.current = false;
    render(<DuelPage at={6} grade="weak" />);
    expect(await screen.findByRole('button', { name: 'Play the rehearsal' })).toBeTruthy();
    expect(createFightStage).toHaveBeenLastCalledWith(expect.anything(), { grade: 'weak' });
    expect(stage.run).not.toHaveBeenCalled();
  });

  it('says what is missing and tries again', async () => {
    stage.load.mockResolvedValueOnce(null);
    render(<DuelPage />);
    expect((await screen.findByRole('alert')).textContent).toContain('could not be loaded');
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    await waitFor(() => expect(stage.run).toHaveBeenCalled());
    cleanup();
    cast.current = { ...cast.current, members: [member('ondin', 'Ondin')] };
    render(<DuelPage />);
    expect((await screen.findByRole('alert')).textContent).toContain('Two fighters');
  });

  it('gives the stage back when the page is left', async () => {
    const { unmount } = render(<DuelPage />);
    await waitFor(() => expect(stage.run).toHaveBeenCalled());
    unmount();
    expect(stage.dispose).toHaveBeenCalled();
  });
});
