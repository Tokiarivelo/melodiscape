import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { ApiError } from '@/lib/api-error';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { I18nProvider, type Locale } from '@/i18n';

const toggle = vi.fn();
const seek = vi.fn();
vi.mock('../hooks/use-forge-audio', () => ({
  useForgeAudio: () => ({ ready: true, playing: false, duration: 180, clock: null, toggle, seek }),
}));
vi.mock('../hooks/use-forge-field', () => ({ useForgeField: () => ({ status: 'error' }) }));
/** A stage handed to the page by the canvas, only in the tests that set it. */
const testStage = vi.hoisted(() => ({ current: null as null | Record<string, unknown> }));
vi.mock('./ForgeCanvas', async () => {
  const { useEffect } = await import('react');
  return {
    ForgeCanvas: ({ onReady }: { onReady: (stage: unknown) => void }) => {
      useEffect(() => {
        if (testStage.current) onReady(testStage.current);
      }, [onReady]);
      return <div data-testid="canvas" />;
    },
  };
});
const bestXrMode = vi.fn().mockResolvedValue(null);
vi.mock('@/xr/forge/forge-stage', () => ({ bestXrMode: () => bestXrMode() }));
const saveToCollection = vi.fn();
vi.mock('../api/forge.api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../api/forge.api')>()),
  saveToCollection: (...args: unknown[]) => saveToCollection(...args),
}));

import { ForgePage } from './ForgePage';

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
  testStage.current = null;
});

describe('ForgePage (req 3)', () => {
  it.each<[Locale, string]>([
    ['en', 'Forge'],
    ['fr', 'Atelier'],
    ['mg', 'Fanaovana'],
  ])('renders in %s with the stage bar, the error state and the transport', (locale, title) => {
    render(
      <I18nProvider locale={locale}>
        <ForgePage />
      </I18nProvider>,
    );
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe(title);
    expect(screen.getByRole('alert')).toBeTruthy();
    expect(screen.getAllByRole('listitem')).toHaveLength(7);
  });

  it('plays with Space and seeks with the arrows', () => {
    render(<ForgePage />);
    fireEvent.keyDown(window, { code: 'Space' });
    expect(toggle).toHaveBeenCalledOnce();
    fireEvent.keyDown(window, { key: 'ArrowRight' });
    expect(seek).toHaveBeenCalledWith(5);
  });
});

describe('object picker (task 2.4)', () => {
  it('starts with the Iron Warden and offers every catalog object', () => {
    render(<ForgePage />);
    const radios = screen.getAllByRole('radio');
    expect(radios.map((r) => r.textContent)).toEqual(['Iron Warden', 'Lyra Strand', 'Bassbreaker', 'Echo the fox', 'The Hollow Regent', 'Lion (study)', 'Cottage', 'Lighthouse', 'Townhouse', 'Music box']);
    expect(radios[0]!.getAttribute('aria-checked')).toBe('true');
  });

  it('takes a known object from the URL and ignores an unknown one', () => {
    render(<ForgePage object="lion-study" />);
    expect(screen.getAllByRole('radio')[5]!.getAttribute('aria-checked')).toBe('true');
    cleanup();
    render(<ForgePage object="someone-else" />);
    expect(screen.getAllByRole('radio')[0]!.getAttribute('aria-checked')).toBe('true');
  });
});

describe('build family (task 3.3)', () => {
  it('shows the build stages of the cottage', () => {
    render(<ForgePage object="cottage" />);
    expect(screen.getByRole('button', { name: 'Ground' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Furniture' })).toBeTruthy();
    expect(screen.queryByRole('alert')).toBeNull();
  });
});

describe('assemble family (task 4.2)', () => {
  it('shows the assemble stages of the music box', () => {
    render(<ForgePage object="music-box" />);
    expect(screen.getByRole('button', { name: 'Parts' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Run' })).toBeTruthy();
  });
});

describe('let the AI choose (task 5.2)', () => {
  it('shows an alert and keeps the object when the director fails', async () => {
    const spy = vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('down'));
    render(<ForgePage object="cottage" />);
    fireEvent.click(screen.getByRole('button', { name: 'Let the AI choose' }));
    expect(await screen.findByText(/could not answer/)).toBeTruthy();
    expect(screen.getAllByRole('radio')[6]!.getAttribute('aria-checked')).toBe('true');
    spy.mockRestore();
  });
});

describe('keep and share (task 6.1)', () => {
  it('offers the snapshot and the export, disabled until the stage exists', () => {
    render(<ForgePage object="cottage" />);
    expect((screen.getByRole('button', { name: 'Snapshot (PNG)' }) as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByRole('button', { name: 'Export 3D (GLB)' }) as HTMLButtonElement).disabled).toBe(true);
  });
});

describe('Muse forge director (task 7.2)', () => {
  it('shows who chose the object', async () => {
    const plan = {
      schema: 'music-world.forge-plan.v1',
      objectId: 'echo-fox',
      family: 'sculpt',
      rim: '#ff8a2a',
      blockMaterial: 'wood',
      title: 'Fox at Dawn',
      seed: 1,
      provider: 'muse',
      model: 'muse-ember-1.1',
    };
    const spy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify(plan)));
    render(<ForgePage object="cottage" />);
    fireEvent.click(screen.getByRole('button', { name: 'Let the AI choose' }));
    expect(await screen.findByText('Chosen by Muse (muse-ember-1.1)')).toBeTruthy();
    expect(screen.getByText('Fox at Dawn')).toBeTruthy();
    expect(screen.getAllByRole('radio')[3]!.getAttribute('aria-checked')).toBe('true');
    spy.mockRestore();
  });
});

describe('save to my collection (task 9.3)', () => {
  it('keeps the current object and links to the collection', async () => {
    saveToCollection.mockResolvedValue({});
    render(<ForgePage object="lighthouse" />);
    fireEvent.click(screen.getByRole('button', { name: 'Save to my collection' }));
    expect(await screen.findByRole('link', { name: /Saved/ })).toBeTruthy();
    expect(saveToCollection).toHaveBeenCalledWith(
      expect.objectContaining({ objectId: 'lighthouse', family: 'build', title: 'Lighthouse', songTitle: 'Neon Nocturne' }),
    );
  });

  it('asks to sign in when signed out', async () => {
    saveToCollection.mockRejectedValue(new ApiError('AUTH_REQUIRED', 401));
    render(<ForgePage object="cottage" />);
    fireEvent.click(screen.getByRole('button', { name: 'Save to my collection' }));
    expect((await screen.findByRole('link', { name: /Sign in to keep/ })).getAttribute('href')).toBe('/sign-in');
  });
});

describe('VR tabletop (task 9.4)', () => {
  it('offers VR only when the browser has a WebXR session', async () => {
    render(<ForgePage />);
    await waitFor(() => expect(bestXrMode).toHaveBeenCalled());
    expect(screen.queryByRole('button', { name: /VR|table/ })).toBeNull();
    cleanup();
    bestXrMode.mockResolvedValue('immersive-ar');
    render(<ForgePage />);
    expect(await screen.findByRole('button', { name: 'View on my table (V)' })).toBeTruthy();
    bestXrMode.mockResolvedValue(null);
  });
});

describe('print export (task 12.2)', () => {
  it('downloads the STL of the finished object at its family print size', async () => {
    const exportStl = vi.fn().mockReturnValue(new ArrayBuffer(84));
    testStage.current = { exportStl, snapshot: vi.fn(), exportGlb: vi.fn(), setRim: vi.fn() };
    const createObjectURL = vi.fn().mockReturnValue('blob:stl');
    const revokeObjectURL = vi.fn();
    Object.assign(URL, { createObjectURL, revokeObjectURL });
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => undefined);
    render(<ForgePage object="cottage" />);
    const button = screen.getByRole('button', { name: 'Export for 3D print (STL)' });
    await waitFor(() => expect((button as HTMLButtonElement).disabled).toBe(false));
    fireEvent.click(button);
    expect(exportStl).toHaveBeenCalledWith('build');
    expect(click).toHaveBeenCalledOnce();
    expect(revokeObjectURL).toHaveBeenCalledWith('blob:stl');
    click.mockRestore();
  });
});
