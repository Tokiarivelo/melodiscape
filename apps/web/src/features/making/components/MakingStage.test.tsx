import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { MakeSwitch } from './MakeSwitch';
import { MakingStage } from './MakingStage';

const shown = vi.fn();
const machine = { show: vi.fn(async () => true), at: shown, performing: () => ({ chapter: 'dial', share: 0.4 }), dispose: vi.fn() };
const chibi = {
  show: vi.fn(async () => true), setPlace: vi.fn(async () => true), setCinema: vi.fn(), perform: vi.fn(() => true), moves: () => [], at: shown,
  performing: () => ({ chapter: null, share: 1, move: null }), dispose: vi.fn(),
};
vi.mock('@/xr/machine-viewer', () => ({ createMachineViewer: () => machine }));
vi.mock('@/xr/chibi-viewer', () => ({ createChibiViewer: () => chibi }));
const loadCast = vi.hoisted(() => vi.fn());
vi.mock('../api/cast.api', () => ({ loadCast }));

const song = { durationSec: 100, beats: [], notes: [], sections: [] };
const clock = { now: () => 12, isPlaying: () => false };
const member = (id: string) => ({ id, title: id, modelUrl: `/api/chibi/cast/${id}/figure.glb`, yaw: 0, detailUrl: null, placeUrl: null, portraitUrl: null });

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

describe('MakingStage', () => {
  it('shows the object asked for at the moment heard, and says what is being made', async () => {
    const loaded = vi.fn();
    render(<MakingStage make={{ kind: 'object', id: 'castle' }} song={song} clock={clock} onChoose={vi.fn()} onLoaded={loaded} />);
    await waitFor(() => expect(loaded).toHaveBeenCalled());
    expect(machine.show).toHaveBeenCalledWith(expect.objectContaining({ kind: 'building', model: 'castle' }), song);
    await waitFor(() => expect(shown).toHaveBeenCalledWith(12));
    expect(await screen.findByText('Dial, 40 %')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Castle' }).getAttribute('aria-pressed')).toBe('true');
  });

  it('gives the character to the song and offers the others', async () => {
    loadCast.mockResolvedValue([{ ...member('fighter'), modelUrl: null }, member('one'), member('two')]);
    const choose = vi.fn();
    render(<MakingStage make={{ kind: 'chibi', id: null }} song={song} clock={clock} onChoose={choose} onLoaded={vi.fn()} />);
    await waitFor(() => expect(chibi.perform).toHaveBeenCalledWith(song));
    expect(chibi.show).toHaveBeenCalledWith('/api/chibi/cast/one/figure.glb', 0, null);
    expect(screen.queryByRole('button', { name: 'fighter' })).toBeNull(); // one of the duel alone makes no song
    fireEvent.click(screen.getByRole('button', { name: 'two' }));
    expect(choose).toHaveBeenCalledWith({ kind: 'chibi', id: 'two' });
  });

  it('says so when the characters or the object cannot be read, and tries again', async () => {
    loadCast.mockRejectedValueOnce(new Error('offline')).mockResolvedValue([member('one')]);
    const { unmount } = render(<MakingStage make={{ kind: 'chibi', id: null }} song={song} clock={clock} onChoose={vi.fn()} onLoaded={vi.fn()} />);
    fireEvent.click(await screen.findByRole('button', { name: 'Try again' }));
    expect(await screen.findByRole('button', { name: 'one' })).toBeTruthy();
    unmount();
    machine.show.mockResolvedValueOnce(false);
    const loaded = vi.fn();
    render(<MakingStage make={{ kind: 'object', id: 'castle' }} song={song} clock={clock} onChoose={vi.fn()} onLoaded={loaded} />);
    expect(await screen.findByRole('alert')).toBeTruthy();
    expect(loaded).toHaveBeenCalled(); // the song does not wait for ever
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    });
    await waitFor(() => expect(machine.show).toHaveBeenCalledTimes(2));
  });
});

it('leaves the picture free while the song plays, the choices one button away', async () => {
  render(<MakingStage make={{ kind: 'object', id: 'castle' }} song={song} clock={{ now: () => 12, isPlaying: () => true }} onChoose={vi.fn()} onLoaded={vi.fn()} />);
  fireEvent.click(await screen.findByRole('button', { name: 'Change' }));
  expect(screen.getByRole('button', { name: 'Castle' })).toBeTruthy();
});

describe('MakeSwitch', () => {
  it('goes from the city to a character and back', () => {
    const choose = vi.fn();
    const { rerender } = render(<MakeSwitch make={null} onChoose={choose} />);
    fireEvent.click(screen.getByRole('radio', { name: 'Chibi' }));
    expect(choose).toHaveBeenLastCalledWith({ kind: 'chibi', id: null });
    rerender(<MakeSwitch make={{ kind: 'chibi', id: null }} onChoose={choose} />);
    fireEvent.click(screen.getByRole('radio', { name: 'City' }));
    expect(choose).toHaveBeenLastCalledWith(null);
  });
});
