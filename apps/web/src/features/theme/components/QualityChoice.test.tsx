import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { I18nProvider } from '@/i18n';
import { readDevice } from '@/xr/device-grade';
import { qualityStore, RENDER_QUALITY_STORAGE_KEY } from '@/xr/quality-tier';
import { QualityChoice } from './QualityChoice';

afterEach(() => {
  cleanup();
  qualityStore.chooseAuto();
});

describe('QualityChoice', () => {
  it('starts automatic and says what was picked, stores a fixed choice, and goes back to automatic', () => {
    render(
      <I18nProvider locale="en">
        <QualityChoice />
      </I18nProvider>,
    );
    const radio = (name: string) => screen.getByRole('radio', { name });
    expect(radio('Auto').getAttribute('aria-checked')).toBe('true');
    expect(screen.queryByText(/Now:/)).toBeNull(); // no world opened yet: the device was not read
    act(() => qualityStore.noteDevice(readDevice({ gpu: 'NVIDIA GeForce GTX 960M' })));
    expect(screen.getByText(/Now: Light/)).toBeTruthy();
    fireEvent.click(radio('High'));
    expect(qualityStore.state).toEqual({ quality: 'high', userChosen: true });
    expect(localStorage.getItem(RENDER_QUALITY_STORAGE_KEY)).toBe('high');
    expect(radio('High').getAttribute('aria-checked')).toBe('true');
    fireEvent.click(radio('Auto'));
    expect(qualityStore.state).toEqual({ quality: 'low', userChosen: false });
    expect(localStorage.getItem(RENDER_QUALITY_STORAGE_KEY)).toBeNull();
  });
});
