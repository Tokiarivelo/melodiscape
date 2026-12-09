'use client';

import type { ForgeTimeline } from '@/engine/forge/types';
import { useT } from '@/i18n';
import { STAGE_KEYS } from '../consts/forge.consts';

interface StageBarProps {
  timeline: ForgeTimeline;
  /** Index of the stage that holds the playhead. */
  current: number;
  onSeek(sec: number): void;
}

const FOCUS =
  'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--mw-focus)]';

/** The stages of the making as segments of the song (requirement 3.1): a click seeks to the stage start. */
export function StageBar({ timeline, current, onSeek }: StageBarProps) {
  const t = useT('forge');
  return (
    <ol aria-label={t('stages')} className="flex w-full min-w-0 gap-0.5">
      {timeline.stages.map((stage, i) => {
        const share = (stage.end - stage.start) / timeline.durationSec;
        const active = i === current;
        const label = t(STAGE_KEYS[stage.id]);
        return (
          <li key={stage.id} className="min-w-0" style={{ flexGrow: share, flexBasis: 0 }}>
            <button
              type="button"
              onClick={() => onSeek(stage.start)}
              aria-current={active ? 'step' : undefined}
              title={label}
              className={`flex h-10 w-full flex-col justify-center rounded-[var(--mw-r-sm)] px-1 text-left text-xs ${FOCUS} ${
                active
                  ? 'bg-[var(--mw-primary)] text-[var(--mw-on-primary)]'
                  : i < current
                    ? 'bg-[var(--mw-surface-2)] text-[var(--mw-text)]'
                    : 'bg-[var(--mw-surface)] text-[var(--mw-text-muted)] hover:bg-[var(--mw-surface-2)]'
              }`}
            >
              <span className="truncate">{label}</span>
            </button>
          </li>
        );
      })}
    </ol>
  );
}
