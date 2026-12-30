import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { I18nProvider } from '@/i18n';
import { NEON_NOCTURNE } from '@/templates/default/test-plate';
import { TemplatePickerDialog } from './TemplatePickerDialog';

afterEach(cleanup);

const OTHER = { ...NEON_NOCTURNE, id: 'other', name: 'Other world' };

describe('TemplatePickerDialog', () => {
  it('selects the picked template, replays the song and closes', () => {
    const selectTemplate = vi.fn();
    const onReplay = vi.fn();
    const onClose = vi.fn();
    const selectPlan = vi.fn();
    const choice = { template: NEON_NOCTURNE, templates: [NEON_NOCTURNE, OTHER], selectTemplate, plan: null, selectPlan };
    render(<I18nProvider locale="en"><TemplatePickerDialog choice={choice} onReplay={onReplay} onClose={onClose} /></I18nProvider>);
    const worlds = screen.getByRole('region', { name: /Worlds/ });
    fireEvent.click(within(worlds).getByRole('button', { name: 'Next' }));
    const plans = screen.getByRole('region', { name: /Ground plans/ });
    fireEvent.click(within(plans).getByRole('button', { name: 'Show Hamlet' }));
    fireEvent.click(screen.getByRole('button', { name: 'Apply and play again' }));
    expect(selectTemplate).toHaveBeenCalledWith('other');
    expect(selectPlan).toHaveBeenCalledWith('hamlet');
    expect(onReplay).toHaveBeenCalledOnce();
    expect(onClose).toHaveBeenCalledOnce();
  });

  it('closes on Escape without changing anything', () => {
    const selectTemplate = vi.fn();
    const onClose = vi.fn();
    const choice = { template: NEON_NOCTURNE, templates: [NEON_NOCTURNE], selectTemplate, plan: null, selectPlan: vi.fn() };
    render(<I18nProvider locale="en"><TemplatePickerDialog choice={choice} onReplay={vi.fn()} onClose={onClose} /></I18nProvider>);
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(onClose).toHaveBeenCalledOnce();
    expect(selectTemplate).not.toHaveBeenCalled();
  });

  it('asks the AI for a new layout of the current world, busy while it runs', () => {
    const regenerate = vi.fn();
    const choice = { template: NEON_NOCTURNE, templates: [NEON_NOCTURNE], selectTemplate: vi.fn(), plan: null, selectPlan: vi.fn() };
    const { rerender } = render(
      <I18nProvider locale="en"><TemplatePickerDialog choice={choice} layout={{ directed: true, regenerating: false, regenerate }} onReplay={vi.fn()} onClose={vi.fn()} /></I18nProvider>,
    );
    fireEvent.click(screen.getByRole('button', { name: 'New AI layout' }));
    expect(regenerate).toHaveBeenCalledOnce();
    rerender(<I18nProvider locale="en"><TemplatePickerDialog choice={choice} layout={{ directed: true, regenerating: true, regenerate }} onReplay={vi.fn()} onClose={vi.fn()} /></I18nProvider>);
    expect(screen.getByRole('button', { name: 'Writing a new layout…' })).toHaveProperty('disabled', true);
  });
});
