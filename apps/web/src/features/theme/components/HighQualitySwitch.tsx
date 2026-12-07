'use client';

import { useSyncExternalStore } from 'react';
import { FOCUS_RING } from '@/components/ui';
import { useT } from '@/i18n';
import { qualityStore, type RenderQuality } from '@/xr/quality-tier';

const subscribe = (onChange: () => void) => qualityStore.subscribe(onChange);
const snapshot = (): RenderQuality => qualityStore.quality;
const serverSnapshot = (): RenderQuality => 'high';

/** "High quality 3D" switch of the account menu (15-render-quality): a stored choice the fps probe never overrides. */
export function HighQualitySwitch() {
  const t = useT('theme');
  const high = useSyncExternalStore(subscribe, snapshot, serverSnapshot) === 'high';
  return (
    <button
      type="button"
      role="switch"
      aria-checked={high}
      title={t('highQualityHint')}
      onClick={() => qualityStore.choose(high ? 'low' : 'high')}
      className={`flex h-9 w-full items-center justify-between gap-3 rounded-[var(--mw-r-sm)] px-2 text-sm hover:bg-[var(--mw-surface-2)] ${FOCUS_RING}`}
    >
      <span>{t('highQuality')}</span>
      <span aria-hidden="true" className={`relative h-5 w-9 rounded-full transition-colors ${high ? 'bg-[var(--mw-primary)]' : 'bg-[var(--mw-border-strong)]'}`}>
        <span className={`absolute top-0.5 h-4 w-4 rounded-full bg-[var(--mw-text)] transition-[left] ${high ? 'left-4' : 'left-0.5'}`} />
      </span>
    </button>
  );
}
