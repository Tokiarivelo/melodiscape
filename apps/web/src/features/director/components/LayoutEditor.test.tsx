import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { I18nProvider } from '@/i18n';
import { NEON_NOCTURNE } from '@/templates/default/test-plate';
import type { DirectedLayoutState } from '../hooks/use-directed-layout';
import type { Layout } from '../lib/layout-edit';
import { LayoutEditor } from './LayoutEditor';

afterEach(cleanup);

const town = {
  inventory: [],
  placed: [],
  seed: 1,
  patches: [],
  sequence: [{ kind: 'recipe:chapel', patch: null, weight: 0.4, district: 'core' }],
} as unknown as Layout;

function state(over: Partial<DirectedLayoutState> = {}): DirectedLayoutState {
  return {
    template: NEON_NOCTURNE,
    directed: true,
    regenerating: false,
    layout: town,
    editable: true,
    dirty: false,
    regenerate: vi.fn(),
    edit: vi.fn(),
    place: vi.fn(),
    discard: vi.fn(),
    save: vi.fn(async () => {}),
    ...over,
  };
}

const ui = (s: DirectedLayoutState) => render(<I18nProvider locale="en"><LayoutEditor state={s} /></I18nProvider>);

describe('LayoutEditor', () => {
  it('edits a weight and a district as a draft', () => {
    const s = state();
    ui(s);
    fireEvent.change(screen.getByLabelText('How often Chapel comes back'), { target: { value: '2' } });
    expect(s.edit).toHaveBeenCalledWith(expect.objectContaining({ sequence: [expect.objectContaining({ weight: 2 })] }));
    fireEvent.click(screen.getByRole('radio', { name: 'Outskirts' }));
    expect(s.edit).toHaveBeenLastCalledWith(expect.objectContaining({ sequence: [expect.objectContaining({ district: 'edge' })] }));
    expect((screen.getByRole('button', { name: 'Save layout' }) as HTMLButtonElement).disabled).toBe(true);
  });

  it('saves a draft and confirms', async () => {
    const s = state({ dirty: true });
    const { rerender } = ui(s);
    fireEvent.click(screen.getByRole('button', { name: 'Save layout' }));
    expect(s.save).toHaveBeenCalled();
    rerender(<I18nProvider locale="en"><LayoutEditor state={{ ...s, dirty: false }} /></I18nProvider>);
    expect((await screen.findByRole('status')).textContent).toContain('Layout saved');
  });

  it('is read only for the demo song but can still regenerate', () => {
    const s = state({ editable: false });
    ui(s);
    expect((screen.getByLabelText('How often Chapel comes back') as HTMLInputElement).disabled).toBe(true);
    expect(screen.queryByRole('button', { name: 'Save layout' })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'New AI layout' }));
    expect(s.regenerate).toHaveBeenCalled();
  });

  it('places an object, then moves and removes a placed one', () => {
    const s = state();
    ui(s);
    fireEvent.click(screen.getByRole('button', { name: 'Place' }));
    expect(s.place).toHaveBeenCalledWith('recipe:chapel', 0, 0);
    cleanup();
    const placed = { id: 'o1', kind: 'tree', x: 2, y: 0, z: -3, yaw: 0, scale: 1, variant: 0, color: null, appear: 'start' };
    const withTree = state({ layout: { ...town, placed: [placed] } as unknown as Layout });
    ui(withTree);
    fireEvent.change(screen.getByLabelText('Tree: left to right'), { target: { value: '5' } });
    expect(withTree.edit).toHaveBeenLastCalledWith(expect.objectContaining({ placed: [expect.objectContaining({ id: 'o1', x: 5, z: -3 })] }));
    fireEvent.click(screen.getByRole('button', { name: 'Remove Tree' }));
    expect(withTree.edit).toHaveBeenLastCalledWith(expect.objectContaining({ placed: [] }));
  });

  it('waits for the layout', () => {
    ui(state({ directed: false, layout: undefined }));
    expect(screen.getByRole('region', { name: 'Object layout' }).getAttribute('aria-busy')).toBe('true');
  });
});
