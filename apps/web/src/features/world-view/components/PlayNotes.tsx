"use client";

import { FOCUS_RING, Icon } from "@/components/ui";
import { useT } from "@/i18n";
import { GLASS_PILL } from "@/lib/glass";
import { stemSampler } from "@/xr/stem-sampler";
import type { NoteEditsApi } from "../hooks/use-note-edits";
import { PanelSwitch } from "./NavPanel";

/** "Play with the notes", in the panel of the view: while on, a click on a note of the world plays it as it sounds in the song. */
export function PlayNotesButton({ api }: { api: NoteEditsApi }) {
  const t = useT("world");
  if (!api.paused) {
    return (
      <p className="flex min-h-10 items-center gap-2.5 px-3 py-1.5 text-[var(--mw-text-muted)]">
        <Icon name="note" size={16} />
        {t("playNotes.pauseFirst")}
      </p>
    );
  }
  return (
    <PanelSwitch
      label={t("playNotes.toggle")}
      on={api.enabled}
      onChange={(on) => {
        if (on) stemSampler.prepare(); // the stems are fetched now, so the first click already has them
        api.setEnabled(on);
      }}
    />
  );
}

/** What to do next, under the bar while one plays with the notes, and the way out of it. */
export function PlayNotesHint({ api }: { api: NoteEditsApi }) {
  const t = useT("world");
  if (!api.enabled) return null;
  return (
    <p className={`pointer-events-auto flex items-center gap-2 py-1 pl-4 pr-1 text-xs text-[var(--mw-text)] sm:ml-32 ${GLASS_PILL}`}>
      {t(api.paused ? "playNotes.hint" : "playNotes.pauseFirst")}
      <button aria-label={t("playNotes.stop")} className={`inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full hover:bg-[var(--mw-surface-2)] ${FOCUS_RING}`} onClick={() => api.setEnabled(false)} title={t("playNotes.stop")} type="button">
        <Icon name="close" size={16} />
      </button>
    </p>
  );
}
