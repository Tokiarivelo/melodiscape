"use client";

import { useState } from "react";
import { useT } from "@/i18n";
import { GLASS_PANEL, GLASS_PILL } from "@/lib/glass";
import type { InventoryEntry, WorldHandle } from "@/xr/world-host";

interface InventoryPopoverProps {
  handle: Pick<WorldHandle, "objectInventory" | "focusObject"> | null;
}

const BUTTON =
  `${GLASS_PILL} px-4 py-2 text-sm text-white ` +
  "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--mw-accent)] " +
  "disabled:opacity-40";
const ACTIVE = "bg-[var(--mw-accent)] text-black";

/** Name of an entry as shown: the kind without its `recipe:` prefix, then the body variant. */
export function entryLabel(entry: InventoryEntry): string {
  const kind = entry.kind.replace(/^recipe:/, "").replace(/_/g, " ");
  return entry.variant ? `${kind} · ${entry.variant.replace(/_/g, " ")}` : kind;
}

/**
 * "Objects" popover: the objects present in the world now (one row per kind and body variant, with its count). Picking
 * one flies the camera to it; previous / next step through its instances, and the viewer orbits round each one.
 */
export function InventoryPopover({ handle }: InventoryPopoverProps) {
  const t = useT("world");
  const [open, setOpen] = useState(false);
  const [entries, setEntries] = useState<InventoryEntry[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [index, setIndex] = useState(0);
  const [missing, setMissing] = useState(false);

  const refresh = (): void => setEntries(handle?.objectInventory() ?? []);
  const focus = (id: string, k: number): void => {
    setSelected(id);
    setIndex(k);
    setMissing(!(handle?.focusObject(id, k) ?? false));
  };
  const current = entries.find((e) => e.id === selected) ?? null;
  const count = current?.count ?? 0;
  const shown = count > 0 ? (((index % count) + count) % count) + 1 : 0;

  return (
    <div className="relative">
      {open && (
        <section
          aria-label={t("inventory.title")}
          className={`absolute left-0 top-full mt-2 max-h-[calc(100vh-12rem)] w-80 max-w-[calc(100vw-2rem)] space-y-3 overflow-y-auto ${GLASS_PANEL} p-4 text-sm`}
          onKeyDown={(e) => {
            if (e.key === "Escape") setOpen(false);
          }}
        >
          <p className="px-1 text-xs text-white/80">{t("inventory.hint")}</p>
          {current && (
            <div aria-label={t("inventory.step")} className="flex items-center gap-2" role="group">
              <button aria-label={t("inventory.previous")} className={BUTTON} onClick={() => focus(current.id, index - 1)} type="button">
                ‹
              </button>
              <span aria-live="polite" className="flex-1 truncate text-center text-white" title={entryLabel(current)}>
                {t("inventory.position", { label: entryLabel(current), n: shown, count })}
              </span>
              <button aria-label={t("inventory.next")} className={BUTTON} onClick={() => focus(current.id, index + 1)} type="button">
                ›
              </button>
            </div>
          )}
          {missing && (
            <p className="px-1 text-xs text-white" role="status">
              {t("inventory.gone")}
            </p>
          )}
          {entries.length === 0 ? (
            <p className="px-1 text-white">{t("inventory.empty")}</p>
          ) : (
            <ul aria-label={t("inventory.title")} className="space-y-1">
              {entries.map((e) => (
                <li key={e.id}>
                  <button
                    aria-pressed={e.id === selected}
                    className={`${BUTTON} flex w-full justify-between gap-3 text-left ${e.id === selected ? ACTIVE : ""}`}
                    onClick={() => focus(e.id, 0)}
                    type="button"
                  >
                    <span className="truncate capitalize">{entryLabel(e)}</span>
                    <span className="font-mono tabular-nums">{e.count}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
          <button className={`${BUTTON} w-full`} onClick={refresh} type="button">
            {t("inventory.refresh")}
          </button>
        </section>
      )}
      <button
        aria-expanded={open}
        className={BUTTON}
        disabled={!handle}
        onClick={() => {
          if (!open) refresh();
          setOpen(!open);
        }}
        type="button"
      >
        {t("inventory.title")}
      </button>
    </div>
  );
}
