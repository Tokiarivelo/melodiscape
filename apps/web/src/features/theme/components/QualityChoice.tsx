'use client';

import { useSyncExternalStore } from 'react';
import { Segmented } from '@/components/ui';
import { useT } from '@/i18n';
import { qualityStore, type RenderQuality } from '@/xr/quality-tier';

type Choice = 'auto' | RenderQuality;

const subscribe = (onChange: () => void) => qualityStore.subscribe(onChange);
const snapshot = () => qualityStore.state;
const SERVER = { quality: 'low', userChosen: false } as const;
const serverSnapshot = () => SERVER;

/** Quality of the 3D world (15-render-quality, ADR 012): picked by the page for this device, or fixed by the person; a fixed choice is stored and never overridden. */
export function QualityChoice() {
  const t = useT('theme');
  const { quality, userChosen } = useSyncExternalStore(subscribe, snapshot, serverSnapshot);
  const name = { auto: t('qualityAuto'), low: t('qualityLow'), high: t('qualityHigh') };
  const choices: readonly Choice[] = ['auto', 'low', 'high'];
  return (
    <div className="flex flex-col gap-1 px-2 pt-2">
      <p className="text-sm">{t('quality')}</p>
      <div>
        <Segmented
          label={t('quality')}
          options={choices.map((value) => ({ value, label: name[value] }))}
          value={userChosen ? quality : 'auto'}
          onChange={(next) => (next === 'auto' ? qualityStore.chooseAuto() : qualityStore.choose(next))}
        />
      </div>
      <p className="text-xs text-[var(--mw-text-muted)]">{userChosen ? t('qualityFixedHint') : qualityStore.known ? t('qualityAutoNow', { tier: name[quality] }) : t('qualityAutoHint')}</p>
    </div>
  );
}
