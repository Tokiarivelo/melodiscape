"use client";

import { FOCUS_RING, Icon } from "@/components/ui";
import { LANDSCAPE_IDS } from "@/engine/landscapes";
import { LAYOUT_MODES } from "@/engine/layout";
import { TIME_MODES, WEATHER_MODES } from "@/engine/weather";
import { useT } from "@/i18n";
import type { ViewPrefs } from "../lib/view-storage";
import { PanelFold } from "./NavPanel";

interface ViewPopoverProps {
  prefs: ViewPrefs;
  onChange(patch: Partial<ViewPrefs>): void;
}

const BUTTON = `rounded-full border border-[var(--mw-border-strong)] px-3.5 py-2 text-sm hover:bg-[var(--mw-surface-2)] ${FOCUS_RING}`;
const ACTIVE = "border-transparent bg-[var(--mw-primary)] text-[var(--mw-on-primary)] hover:bg-[var(--mw-primary-hover)]";

/** The sky and the mood, a fold of the panel of the view: how the structures are arranged, and the northern-lights mode where notes hang in the sky. */
export function ViewPopover({ prefs, onChange }: ViewPopoverProps) {
  const t = useT("world");
  return (
    <PanelFold icon={<Icon name="sky" size={16} />} title={t("view.title")}>
      <button
        aria-pressed={prefs.dome}
        className={`${BUTTON} w-full text-left ${prefs.dome ? ACTIVE : ""}`}
        onClick={() => onChange({ dome: !prefs.dome })}
        type="button"
      >
        {t("view.dome")}
      </button>
      <p className="px-1 text-xs text-[var(--mw-text-muted)]">{t("view.domeHint")}</p>
      {prefs.dome && (
        <div aria-label={t("view.landscape")} className="flex flex-wrap gap-2" role="group">
          {LANDSCAPE_IDS.map((id) => (
            <button
              aria-pressed={prefs.landscape === id}
              className={`${BUTTON} ${prefs.landscape === id ? ACTIVE : ""}`}
              key={id}
              onClick={() => onChange({ landscape: id })}
              type="button"
            >
              {t(`view.landscape.${id}`)}
            </button>
          ))}
        </div>
      )}
      <button
        aria-pressed={prefs.aurora}
        className={`${BUTTON} w-full text-left ${prefs.aurora ? ACTIVE : ""}`}
        onClick={() => onChange({ aurora: !prefs.aurora })}
        type="button"
      >
        {t("view.aurora")}
      </button>
      <p className="px-1 text-xs text-[var(--mw-text-muted)]">{t("view.auroraHint")}</p>
      <div aria-label={t("view.layout")} className="flex flex-wrap gap-2" role="group">
        {LAYOUT_MODES.map((id) => (
          <button
            aria-pressed={prefs.layout === id}
            className={`${BUTTON} ${prefs.layout === id ? ACTIVE : ""}`}
            key={id}
            onClick={() => onChange({ layout: id })}
            type="button"
          >
            {t(`view.layout.${id}`)}
          </button>
        ))}
      </div>
      <div aria-label={t("view.weather")} className="flex flex-wrap gap-2" role="group">
        {WEATHER_MODES.map((id) => (
          <button
            aria-pressed={prefs.weather === id}
            className={`${BUTTON} ${prefs.weather === id ? ACTIVE : ""}`}
            key={id}
            onClick={() => onChange({ weather: id })}
            type="button"
          >
            {t(`view.weather.${id}`)}
          </button>
        ))}
      </div>
      <div aria-label={t("view.time")} className="flex flex-wrap gap-2" role="group">
        {TIME_MODES.map((id) => (
          <button
            aria-pressed={prefs.time === id}
            className={`${BUTTON} ${prefs.time === id ? ACTIVE : ""}`}
            key={id}
            onClick={() => onChange({ time: id })}
            type="button"
          >
            {t(`view.time.${id}`)}
          </button>
        ))}
      </div>
      <button
        aria-pressed={prefs.realSky}
        className={`${BUTTON} w-full text-left ${prefs.realSky ? ACTIVE : ""}`}
        onClick={() => onChange({ realSky: !prefs.realSky })}
        type="button"
      >
        {t("view.realSky")}
      </button>
    </PanelFold>
  );
}
