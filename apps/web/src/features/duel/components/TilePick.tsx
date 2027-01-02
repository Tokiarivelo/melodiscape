'use client';

import { useRef, type KeyboardEvent, type ReactNode } from 'react';
import { FOCUS_RING } from '@/components/ui';

export interface Tile {
  readonly id: string;
  /** What it is called, for a reader of the screen. */
  readonly title: string;
  /** What is written under the picture. */
  readonly under: string;
  readonly picture: ReactNode;
}
interface TilePickProps {
  readonly label: string;
  /** Said beside the label: what was chosen, when the tiles do not say it. */
  readonly told?: string;
  readonly tiles: readonly Tile[];
  readonly value: string;
  /** Shape of the pictures, as a class (`aspect-[5/4]`). */
  readonly shape: string;
  onChange(id: string): void;
}

/** A choice by pictures, in rows of five: all of them are seen at once, on a phone too. Arrows go from one to the next. */
export function TilePick({ label, told, tiles, value, shape, onChange }: TilePickProps) {
  const buttons = useRef<(HTMLButtonElement | null)[]>([]);
  const onKeyDown = (event: KeyboardEvent, at: number): void => {
    const by = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
    if (!by) return;
    event.preventDefault();
    const next = (at + by + tiles.length) % tiles.length;
    onChange(tiles[next]!.id);
    buttons.current[next]?.focus();
  };
  return (
    <div className="flex flex-col gap-1.5">
      <p aria-hidden className="flex gap-2 text-xs text-[var(--mw-text-muted)]">
        {label}
        {told && <span className="truncate text-[var(--mw-text)]">{told}</span>}
      </p>
      <div aria-label={label} className="grid grid-cols-5 gap-1.5" role="radiogroup">
        {tiles.map(({ id, title, under, picture }, at) => {
          const chosen = id === value;
          return (
            <button
              aria-checked={chosen}
              aria-label={title}
              className={`min-w-0 overflow-hidden rounded-[var(--mw-r-sm)] border-2 bg-[var(--mw-surface-2)] text-center ${chosen ? 'border-[var(--mw-primary)]' : 'border-transparent hover:border-[var(--mw-border-strong)]'} ${FOCUS_RING}`}
              key={id}
              onClick={() => onChange(id)}
              onKeyDown={(event) => onKeyDown(event, at)}
              ref={(node) => {
                buttons.current[at] = node;
              }}
              role="radio"
              tabIndex={chosen ? 0 : -1}
              type="button"
            >
              <span className={`grid w-full place-items-center overflow-hidden text-[var(--mw-text-muted)] ${shape}`}>{picture}</span>
              <span className="block truncate px-0.5 pb-0.5 text-[0.6875rem] leading-4" title={title}>
                {under}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
