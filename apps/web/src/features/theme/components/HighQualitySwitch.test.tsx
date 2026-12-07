import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { I18nProvider } from '@/i18n';
import { qualityStore, RENDER_QUALITY_STORAGE_KEY } from '@/xr/quality-tier';
import { HighQualitySwitch } from './HighQualitySwitch';

afterEach(() => {
  cleanup();
  localStorage.removeItem(RENDER_QUALITY_STORAGE_KEY);
});

describe('HighQualitySwitch', () => {
  it('shows the tier and stores the user choice', () => {
    render(
      <I18nProvider locale="en">
        <HighQualitySwitch />
      </I18nProvider>,
    );
    const toggle = screen.getByRole('switch', { name: 'High quality 3D' });
    const before = qualityStore.quality;
    expect(toggle.getAttribute('aria-checked')).toBe(String(before === 'high'));
    fireEvent.click(toggle);
    const after = before === 'high' ? 'low' : 'high';
    expect(qualityStore.state).toEqual({ quality: after, userChosen: true });
    expect(localStorage.getItem(RENDER_QUALITY_STORAGE_KEY)).toBe(after);
    expect(toggle.getAttribute('aria-checked')).toBe(String(after === 'high'));
  });
});
