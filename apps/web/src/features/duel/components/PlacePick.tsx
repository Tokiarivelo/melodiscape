'use client';

import { useT } from '@/i18n';
import { placePicture } from '../consts/duel.consts';
import { lastName, type DuelFighter } from '../lib/fighters';
import { TilePick } from './TilePick';

/** Where: each place is the home of a fighter, seen as the duel will see it. */
export function PlacePick({ places, value, onChange }: { places: readonly DuelFighter[]; value: string; onChange(id: string): void }) {
  const t = useT('duel');
  const tiles = places.map(({ id, title }) => ({
    id,
    title: t('placeOf', { name: title }),
    under: lastName(title),
    // eslint-disable-next-line @next/next/no-img-element -- small same-origin picture
    picture: <img alt="" className="size-full object-cover" height={200} loading="lazy" src={placePicture(id)} width={320} />,
  }));
  const there = places.find((f) => f.id === value);
  return <TilePick label={t('place')} onChange={onChange} shape="aspect-[8/5]" tiles={tiles} told={there && t('placeOf', { name: there.title })} value={value} />;
}
