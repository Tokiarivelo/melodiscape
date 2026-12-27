"use client";

import { useState } from "react";
import { FOCUS_RING, Icon } from "@/components/ui";
import { objectsHref } from "@/features/object-viewer";
import { useT } from "@/i18n";
import { categoryOf, fileLabel, OBJECT_CATEGORIES, type ObjectCategory } from "@/xr/object-catalog";
import type { InventoryEntry, WorldHandle } from "@/xr/world-host";
import { PanelFold } from "./NavPanel";

interface InventoryPopoverProps {
  handle: Pick<WorldHandle, "objectInventory"> | null;
}

const BUTTON = `rounded-full border border-[var(--mw-border-strong)] px-3.5 py-2 text-sm hover:bg-[var(--mw-surface-2)] ${FOCUS_RING}`;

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
 * "Objects", a fold of the panel of the view: the objects present in the world now, by category. Each one opens in the object viewer page (a new
 * tab), where it is shown alone and can be turned round smoothly, away from the heavy world.
 */
export function InventoryPopover({ handle }: InventoryPopoverProps) {
  const t = useT("world");
  const [entries, setEntries] = useState<InventoryEntry[]>([]);
  const refresh = (): void => setEntries(handle?.objectInventory() ?? []);
  const { groups, procedural } = groupInventory(entries);
  const files = groups.flatMap((g) => g.items.map((i) => i.file));
  // The object page links back to this world (path and query: the same song, template and plan).
  const from = typeof window === "undefined" ? undefined : window.location.pathname + window.location.search;

  return (
    <PanelFold disabled={!handle} icon={<Icon name="cube" size={16} />} onOpen={refresh} title={t("inventory.title")}>
      <p className="px-1 text-xs text-[var(--mw-text-muted)]">{t("inventory.hint")}</p>
      {files.length > 0 && (
        <a className={`${BUTTON} block text-center`} href={objectsHref(files[0]!, files, from)} rel="noopener" target="_blank">
          {t("inventory.openAll")}
        </a>
      )}
      {groups.length === 0 && <p className="px-1">{t("inventory.empty")}</p>}
      {groups.map((g) => (
        <div key={g.category}>
          <h3 className="px-1 pb-1 text-xs font-semibold uppercase tracking-wide text-[var(--mw-text-muted)]">{t(`objects.category.${g.category}`)}</h3>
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
      {procedural > 0 && <p className="px-1 text-xs text-[var(--mw-text-muted)]">{t("inventory.procedural", { count: procedural })}</p>}
      <button className={`${BUTTON} w-full`} onClick={refresh} type="button">
        {t("inventory.refresh")}
      </button>
    </PanelFold>
  );
}
