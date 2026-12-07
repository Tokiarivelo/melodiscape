"use client";

import { useState } from "react";
import { objectsHref } from "@/features/object-viewer";
import { useT } from "@/i18n";
import { GLASS_PANEL, GLASS_PILL } from "@/lib/glass";
import { categoryOf, fileLabel, OBJECT_CATEGORIES, type ObjectCategory } from "@/xr/object-catalog";
import type { InventoryEntry, WorldHandle } from "@/xr/world-host";

interface InventoryPopoverProps {
  handle: Pick<WorldHandle, "objectInventory"> | null;
}

const BUTTON =
  `${GLASS_PILL} px-4 py-2 text-sm text-white ` +
  "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--mw-accent)] " +
  "disabled:opacity-40";

export interface InventoryGroup {
  readonly category: ObjectCategory;
  readonly items: readonly { readonly file: string; readonly count: number }[];
}

/**
 * The world's objects by category: one row per model file (the counts of its meshes added up), in category order, then
 * by name; procedural shapes (no file) are counted apart. Pure.
 */
export function groupInventory(entries: readonly InventoryEntry[]): { groups: InventoryGroup[]; procedural: number } {
  const counts = new Map<string, number>();
  let procedural = 0;
  for (const e of entries) {
    if (e.file) counts.set(e.file, (counts.get(e.file) ?? 0) + e.count);
    else procedural += e.count;
  }
  const groups = OBJECT_CATEGORIES.map((category) => ({
    category,
    items: [...counts.entries()]
      .filter(([file]) => categoryOf(file) === category)
      .map(([file, count]) => ({ file, count }))
      .sort((a, b) => a.file.localeCompare(b.file)),
  })).filter((g) => g.items.length > 0);
  return { groups, procedural };
}

/**
 * "Objects" popover: the objects present in the world now, by category. Each one opens in the object viewer page (a new
 * tab), where it is shown alone and can be turned round smoothly, away from the heavy world.
 */
export function InventoryPopover({ handle }: InventoryPopoverProps) {
  const t = useT("world");
  const [open, setOpen] = useState(false);
  const [entries, setEntries] = useState<InventoryEntry[]>([]);
  const refresh = (): void => setEntries(handle?.objectInventory() ?? []);
  const { groups, procedural } = groupInventory(entries);
  const files = groups.flatMap((g) => g.items.map((i) => i.file));
  // The object page links back to this world (path and query: the same song, template and plan).
  const from = typeof window === "undefined" ? undefined : window.location.pathname + window.location.search;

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
          {files.length > 0 && (
            <a className={`${BUTTON} block text-center`} href={objectsHref(files[0]!, files, from)} rel="noopener" target="_blank">
              {t("inventory.openAll")}
            </a>
          )}
          {groups.length === 0 && <p className="px-1 text-white">{t("inventory.empty")}</p>}
          {groups.map((g) => (
            <div key={g.category}>
              <h3 className="px-1 pb-1 text-xs font-semibold uppercase tracking-wide text-white/80">{t(`objects.category.${g.category}`)}</h3>
              <ul className="space-y-1">
                {g.items.map((item) => (
                  <li key={item.file}>
                    <a
                      className={`${BUTTON} flex w-full justify-between gap-3 text-left`}
                      href={objectsHref(item.file, files, from)}
                      rel="noopener"
                      target="_blank"
                    >
                      <span className="truncate capitalize">{fileLabel(item.file)}</span>
                      <span className="font-mono tabular-nums">{item.count}</span>
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          ))}
          {procedural > 0 && <p className="px-1 text-xs text-white/80">{t("inventory.procedural", { count: procedural })}</p>}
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
