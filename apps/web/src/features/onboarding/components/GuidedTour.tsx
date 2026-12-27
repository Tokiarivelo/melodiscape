'use client';

import { useT } from '@/i18n';
import { GLASS_PANEL, GLASS_PILL } from '@/lib/glass';
import { useTour } from '../hooks/use-tour';

const BUTTON = 'rounded-full px-4 py-2 max-sm:min-h-10 text-sm font-medium focus-visible:outline focus-visible:outline-2';

/** Short first-visit tour of the demo world, plus a small button to see it again. Not modal: the world stays usable. */
export function GuidedTour() {
  const t = useT('common');
  const tour = useTour();
  if (tour.step === null) {
    // Out of the way of the controls of a vehicle, and of the thumbs on a touch screen.
    return (
      <button
        className={`${BUTTON} absolute bottom-[calc(var(--mw-dock-h,5rem)+0.5rem)] left-1/2 z-10 -translate-x-1/2 max-sm:left-auto max-sm:right-3 max-sm:translate-x-0 [body:has([data-hands=vehicle])_&]:hidden [body:has([data-nav-busy])_&]:hidden [@media(pointer:coarse)]:[body:has([data-hands])_&]:hidden ${GLASS_PILL}`}
        onClick={tour.restart}
        type="button"
      >
        {t('tour.again')}
      </button>
    );
  }
  const last = tour.index + 1 === tour.total;
  return (
    <section
      aria-labelledby="mw-tour-title"
      className={`absolute inset-x-3 bottom-[calc(var(--mw-dock-h,5rem)+0.5rem)] z-20 mx-auto max-w-sm ${GLASS_PANEL} p-4 max-sm:p-3`}
      role="dialog"
    >
      <p className="text-xs opacity-70">{t('tour.progress', { current: tour.index + 1, total: tour.total })}</p>
      <h2 className="mt-1 text-base font-semibold text-[var(--mw-primary-text)]" id="mw-tour-title">
        {t(`tour.${tour.step}.title`)}
      </h2>
      <p className="mt-1 text-sm max-sm:text-xs">{t(`tour.${tour.step}.body`)}</p>
      <div className="mt-3 flex justify-between gap-2">
        <button className={`${BUTTON} border border-white/40`} onClick={tour.close} type="button">
          {t('tour.skip')}
        </button>
        <button className={`${BUTTON} bg-[var(--mw-secondary)] text-[var(--mw-bg)]`} onClick={tour.next} type="button">
          {t(last ? 'tour.done' : 'tour.next')}
        </button>
      </div>
    </section>
  );
}
