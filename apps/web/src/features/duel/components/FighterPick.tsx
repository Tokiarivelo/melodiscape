'use client';

import { useRef, type KeyboardEvent } from 'react';
import { FOCUS_RING, Icon } from '@/components/ui';
import type { DuelFighter } from '../lib/fighters';

interface FighterPickProps {
  readonly label: string;
  readonly fighters: readonly DuelFighter[];
  readonly value: string;
  /** A last tile that lets chance choose: its value, what it says, and whom it drew. */
  readonly chance?: { readonly value: string; readonly title: string; readonly drawn: string };
  onChange(id: string): void;
}

/** The fighters by their portraits, in rows of five: all of them are seen at once, on a phone too. Arrows go from one to the next. Chance can be asked again. */
export function FighterPick({ label, fighters, value, chance, onChange }: FighterPickProps) {
  const tiles = useRef<(HTMLButtonElement | null)[]>([]);
  const options = [...fighters.map(({ id, title, portrait }) => ({ id, title, portrait })), ...(chance ? [{ id: chance.value, title: chance.title, portrait: null }] : [])];
  const onKeyDown = (event: KeyboardEvent, at: number): void => {
    const by = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
    if (!by) return;
    event.preventDefault();
    const next = (at + by + options.length) % options.length;
    onChange(options[next]!.id);
    tiles.current[next]?.focus();
  };
  return (
    <div className="flex flex-col gap-1.5">
      <p aria-hidden className="flex gap-2 text-xs text-[var(--mw-text-muted)]">
        {label}
        {chance && value === chance.value && <span className="truncate text-[var(--mw-text)]">{chance.drawn}</span>}
      </p>
      <div aria-label={label} className="grid grid-cols-5 gap-1.5" role="radiogroup">
        {options.map(({ id, title, portrait }, at) => {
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
                tiles.current[at] = node;
              }}
              role="radio"
              tabIndex={chosen ? 0 : -1}
              type="button"
            >
              <span className="grid aspect-[5/4] w-full place-items-center overflow-hidden text-[var(--mw-text-muted)]">
                {portrait ? (
                  // eslint-disable-next-line @next/next/no-img-element -- small same-origin picture
                  <img alt="" className="size-full origin-[50%_58%] scale-[1.9] object-cover" height={360} loading="lazy" src={portrait} width={480} />
                ) : (
                  <Icon name={chance?.value === id ? 'shuffle' : 'figure'} size={22} />
                )}
              </span>
              <span className="block truncate px-0.5 pb-0.5 text-[0.6875rem] leading-4" title={title}>
                {/* A rank before the name does not fit: the name is what is looked for. */}
                {portrait ? title.split(' ').at(-1) : title}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
