'use client';

import { Icon } from '@/components/ui';
import { lastName, type DuelFighter } from '../lib/fighters';
import { TilePick } from './TilePick';

interface FighterPickProps {
  readonly label: string;
  readonly fighters: readonly DuelFighter[];
  readonly value: string;
  /** A last tile that lets chance choose: its value, what it says, and whom it drew. */
  readonly chance?: { readonly value: string; readonly title: string; readonly drawn: string };
  onChange(id: string): void;
}

/** The fighters by their portraits. Chance can be asked again. */
export function FighterPick({ label, fighters, value, chance, onChange }: FighterPickProps) {
  const tiles = fighters.map(({ id, title, portrait }) => ({
    id,
    title,
    under: lastName(title),
    // eslint-disable-next-line @next/next/no-img-element -- small same-origin picture
    picture: portrait ? <img alt="" className="size-full origin-[50%_58%] scale-[1.9] object-cover" height={360} loading="lazy" src={portrait} width={480} /> : <Icon name="figure" size={22} />,
  }));
  return (
    <TilePick
      label={label}
      onChange={onChange}
      shape="aspect-[5/4]"
      tiles={chance ? [...tiles, { id: chance.value, title: chance.title, under: chance.title, picture: <Icon name="shuffle" size={22} /> }] : tiles}
      told={chance && value === chance.value ? chance.drawn : undefined}
      value={value}
    />
  );
}
