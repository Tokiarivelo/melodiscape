'use client';

import { Button, FOCUS_RING, Panel, PanelHeader } from '@/components/ui';
import { useLocale, useT } from '@/i18n';
import { DEFAULT_CLOTH, WEAR_NONE, WEAR_OWN } from '../consts/chibi-gallery.consts';
import { BARE_SLOTS, randomOutfit, WEAR_SLOT_ORDER, wholeOutfit, type OutfitPicks, type Wardrobe, type WearPick, type WearSlot } from '../lib/wardrobe';

interface ChibiWardrobeProps {
  /** The figure on stage. */
  id: string;
  wardrobe: Wardrobe;
  picks: OutfitPicks;
  onPicks(picks: OutfitPicks): void;
  /** False when a piece could not be loaded. */
  whole: boolean;
}

const FIELD = `h-10 min-w-0 rounded-[var(--mw-r-sm)] border border-[var(--mw-border-strong)] bg-[var(--mw-surface-2)] px-2 text-sm text-[var(--mw-text)] max-sm:h-11 ${FOCUS_RING}`;

/** What the figure wears: one piece and one colour a slot, a whole outfit at once, a surprise, or its own clothes back. */
export function ChibiWardrobe({ id, wardrobe, picks, onPicks, whole }: ChibiWardrobeProps) {
  const t = useT('chibi');
  const { locale } = useLocale();
  const figures = new Map(WEAR_SLOT_ORDER.flatMap((slot) => wardrobe[slot].map((o) => [o.id, o.figure] as const)));
  const set = (slot: WearSlot, patch: Partial<WearPick>) => {
    const now = picks[slot] ?? { from: WEAR_OWN, colour: null };
    onPicks({ ...picks, [slot]: { ...now, ...patch } });
  };

  return (
    <Panel header={<PanelHeader title={t('wardrobe')} />} label={t('wardrobe')}>
      <div className="flex flex-col gap-3 p-3">
        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label={t('wearAll')}
            className={`${FIELD} min-w-0 basis-48 flex-1 truncate sm:max-w-72`}
            onChange={(e) => e.target.value && onPicks(e.target.value === id ? {} : wholeOutfit(e.target.value, wardrobe))}
            value=""
          >
            <option value="">{t('wearAll')}</option>
            {[...figures].map(([figure, title]) => (
              <option key={figure} value={figure}>
                {title}
              </option>
            ))}
          </select>
          <Button className="max-sm:h-11" onClick={() => onPicks(randomOutfit(wardrobe, Math.random))} size="sm" variant="secondary">
            {t('wearRandom')}
          </Button>
          <Button className="max-sm:h-11" disabled={Object.keys(picks).length === 0} onClick={() => onPicks({})} size="sm" variant="ghost">
            {t('wearOwnAll')}
          </Button>
        </div>
        <ul className="grid grid-cols-1 gap-x-6 gap-y-2 md:grid-cols-2">
          {WEAR_SLOT_ORDER.filter((slot) => wardrobe[slot].length > 0).map((slot) => {
            const pick = picks[slot] ?? { from: WEAR_OWN, colour: null };
            const name = t(`slot.${slot}`);
            return (
              <li className="flex min-w-0 items-center gap-2" key={slot}>
                <label className="w-24 shrink-0 text-sm text-[var(--mw-text-muted)]" htmlFor={`wear-${slot}`}>
                  {name}
                </label>
                <select className={`${FIELD} min-w-0 flex-1 truncate`} id={`wear-${slot}`} onChange={(e) => set(slot, { from: e.target.value })} value={pick.from}>
                  <option value={WEAR_OWN}>{t('wearOwn')}</option>
                  {BARE_SLOTS.includes(slot) && <option value={WEAR_NONE}>{t('wearNone')}</option>}
                  {wardrobe[slot]
                    .filter((o) => o.id !== id || (slot === 'prop_l' && wardrobe.prop_r.includes(o)))
                    .map((o) => (
                      <option key={o.id} value={o.id}>
                        {locale === 'fr' ? o.titleFr : o.title}
                      </option>
                    ))}
                </select>
                <input
                  aria-label={t('wearColour', { piece: name })}
                  className={`h-10 w-10 shrink-0 cursor-pointer rounded-[var(--mw-r-sm)] border border-[var(--mw-border-strong)] bg-[var(--mw-surface-2)] p-1 disabled:cursor-default disabled:opacity-40 max-sm:h-11 max-sm:w-11 ${FOCUS_RING}`}
                  disabled={pick.from === WEAR_NONE}
                  onChange={(e) => set(slot, { colour: e.target.value })}
                  type="color"
                  value={pick.colour ?? DEFAULT_CLOTH}
                />
                <Button
                  aria-label={t('wearColourReset', { piece: name })}
                  className={`max-sm:h-11 ${pick.colour ? '' : 'invisible'}`}
                  onClick={() => set(slot, { colour: null })}
                  size="sm"
                  variant="ghost"
                >
                  <span aria-hidden="true">↺</span>
                </Button>
              </li>
            );
          })}
        </ul>
        {!whole && (
          <p className="text-sm text-[var(--mw-danger)]" role="alert">
            {t('wearFailed')}
          </p>
        )}
      </div>
    </Panel>
  );
}
