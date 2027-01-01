'use client';

import { useT } from '@/i18n';
import { SELECT } from '../consts/panel.consts';
import type { DuelFighter } from '../lib/fighters';

/** Where: each place is the home of a fighter and has its name. */
export function PlacePick({ places, value, onChange }: { places: readonly DuelFighter[]; value: string; onChange(id: string): void }) {
  const t = useT('duel');
  return (
    <label className="flex flex-col gap-1.5">
      <span className="text-xs text-[var(--mw-text-muted)]">{t('place')}</span>
      <select className={SELECT} onChange={(e) => onChange(e.target.value)} value={value}>
        {places.map((f) => (
          <option key={f.id} value={f.id}>
            {t('placeOf', { name: f.title })}
          </option>
        ))}
      </select>
    </label>
  );
}
