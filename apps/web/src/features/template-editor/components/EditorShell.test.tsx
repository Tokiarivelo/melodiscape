import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { useToasts } from '@/components/ui/toast.store';
import { stashTemplate, UNSAVED_KEY } from '@/lib/template-stash';
import { NEON_NOCTURNE } from '@/templates/default/test-plate';
import { EditorShell } from './EditorShell';

const router = vi.hoisted(() => ({ replace: vi.fn(), push: vi.fn(), refresh: vi.fn() }));
vi.mock('next/navigation', () => ({ useRouter: () => router }));
vi.mock('@/features/player', () => ({ PreviewPlayback: () => null }));
vi.mock('@/features/auth', () => ({
  AUTH_ROUTES: { signIn: '/sign-in', afterSignIn: '/templates' },
  useSession: () => ({ status: 'ready', user: null, signOut: () => undefined }),
}));
vi.mock('@/features/template-store', () => ({
  getStoreTemplate: vi.fn(async () => Promise.reject(new Error('404'))),
  createStoreTemplate: vi.fn(),
  updateStoreTemplate: vi.fn(),
  publishStoreTemplate: vi.fn(),
  uploadThumbnail: vi.fn(),
  renderThumbnail: vi.fn(),
}));

afterEach(() => {
  cleanup();
  window.sessionStorage.clear();
  window.localStorage.clear();
});

describe('EditorShell', () => {
  it('stands a forged object as a landmark (spec 18 task 11.2), then drops `place` from the address', async () => {
    render(<EditorShell from={null} projectId={null} place="forge_cottage" />);
    await screen.findByText('Editing a copy of “Living City”');
    expect(screen.getByText('Unsaved changes')).toBeTruthy();
    expect(useToasts.getState().items.at(-1)?.text).toMatch(/forged object stands at the centre/);
    expect(router.replace).toHaveBeenCalledWith('/editor', { scroll: false });
  });

  it('says so when the forged object cannot be placed', async () => {
    render(<EditorShell from={null} projectId={null} place="forge_lion_study" />);
    await screen.findByText('Editing a copy of “Living City”');
    expect(useToasts.getState().items.at(-1)).toMatchObject({ tone: 'error', text: 'This forged object could not be placed in the world.' });
  });

  it('opens the default look as a copy, and works fully when signed out', async () => {
    render(<EditorShell from={null} projectId={null} />);
    expect(await screen.findByText('Editing a copy of “Living City”')).toBeTruthy();
    expect((screen.getByLabelText('Template name') as HTMLInputElement).value).toBe('Living City (copy)');
    fireEvent.change(screen.getByLabelText('Template name'), { target: { value: 'Mine' } });
    expect(screen.getByText('Unsaved changes')).toBeTruthy();
    expect(screen.getByRole('link', { name: 'Sign in to save' })).toBeTruthy();
  });

  it('hides and shows the glass panel, keeping the draft', async () => {
    render(<EditorShell from={null} projectId={null} />);
    await screen.findByText('Editing a copy of “Living City”');
    fireEvent.change(screen.getByLabelText('Template name'), { target: { value: 'Mine' } });
    fireEvent.click(screen.getByRole('button', { name: 'Hide panel' }));
    const panel = screen.getByLabelText('Template editor panel', { selector: 'aside' });
    expect(panel.getAttribute('aria-hidden')).toBe('true');
    expect(panel.hasAttribute('inert')).toBe(true);
    fireEvent.click(screen.getByRole('button', { name: 'Show panel' }));
    expect(panel.getAttribute('aria-hidden')).toBe('false');
    expect((screen.getByLabelText('Template name') as HTMLInputElement).value).toBe('Mine');
  });

  it('restores the unsaved document after the sign-in round trip', async () => {
    stashTemplate({ ...NEON_NOCTURNE, name: 'Half done', id: 'half-done' }, UNSAVED_KEY);
    render(<EditorShell from={null} projectId={null} />);
    await waitFor(() => expect((screen.getByLabelText('Template name') as HTMLInputElement).value).toBe('Half done'));
  });

  it('shows the error and offers the default template when the source cannot be loaded', async () => {
    render(<EditorShell from="0190-missing" projectId={null} />);
    expect(await screen.findByRole('alert')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Start from the default look' }));
    expect(await screen.findByLabelText('Template name')).toBeTruthy();
  });
});
