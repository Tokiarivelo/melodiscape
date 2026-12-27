"use client";

import type { ReactElement } from "react";
import { FOCUS_RING, Icon } from "@/components/ui";
import { useT } from "@/i18n";
import { familyOf, routeBase, routeFamilies, routeGroups, ROUTE_LABELS, type FamilyId } from "../lib/ride-groups";
import { BalloonIcon } from "./NavIcons";
import { PanelSection } from "./NavPanel";

export function FamilyIcon({ family, size = 16 }: { family: FamilyId; size?: number }): ReactElement {
  if (family === "float") return <BalloonIcon className={size > 16 ? "h-[18px] w-[18px]" : "h-4 w-4"} />;
  return <Icon name={family === "rail" ? "train" : family === "road" ? "car" : family === "air" ? "plane" : family === "water" ? "boat" : "world"} size={size} />;
}

/** Name of a vehicle ("Line A 2", "Helicopter") and its family. */
export function useRouteName(): (id: string, routes: readonly string[]) => { readonly name: string; readonly family: FamilyId } {
  const t = useT("world");
  return (id, routes) => {
    const base = routeBase(id);
    const label = t(ROUTE_LABELS[base] ?? "nav.route.metro-A");
    const mates = routeGroups(routes).find((g) => g.base === base)?.ids ?? [];
    return { name: mates.length > 1 ? `${label} ${mates.indexOf(id) + 1}` : label, family: familyOf(base) };
  };
}

/** A name of more letters than this takes the whole line. */
const LONG = 19;
const PICK = `h-10 rounded-[var(--mw-r-md)] border transition-colors duration-[var(--mw-dur-fast)] ${FOCUS_RING}`;
const OTHER = "border-[var(--mw-border-strong)] hover:bg-[var(--mw-surface-2)]";
const MINE = "border-transparent bg-[var(--mw-primary)] font-medium text-[var(--mw-on-primary)]";

/** Every vehicle of the world, by family: one line for each kind, one number for each vehicle of a kind. */
export function VehiclePanel({ routes, current, onPick }: { routes: readonly string[]; current: string | null; onPick(id: string): void }): ReactElement {
  const t = useT("world");
  const nameOf = useRouteName();
  return (
    <>
      {routeFamilies(routes).map(({ id: family, groups }) => (
        <PanelSection icon={<FamilyIcon family={family} />} key={family} title={t(`nav.kind.${family}`)}>
          <div className="grid grid-flow-dense grid-cols-2 gap-1.5">
            {[...groups].sort((a, b) => Number(b.ids.length > 1) - Number(a.ids.length > 1)).map(({ base, ids }) =>
              ids.length === 1 ? (
                <button aria-pressed={current === ids[0]} className={`${PICK} truncate px-3 text-left ${nameOf(ids[0]!, routes).name.length > LONG ? "col-span-2" : ""} ${current === ids[0] ? MINE : OTHER}`} key={base} onClick={() => onPick(ids[0]!)} title={nameOf(ids[0]!, routes).name} type="button">
                  {nameOf(ids[0]!, routes).name}
                </button>
              ) : (
                <div className="col-span-2 flex items-center gap-1.5" key={base}>
                  <span className="min-w-0 flex-1 truncate pl-3">{t(ROUTE_LABELS[base] ?? "nav.route.metro-A")}</span>
                  {ids.map((id, i) => (
                    <button aria-label={nameOf(id, routes).name} aria-pressed={current === id} className={`${PICK} w-10 shrink-0 tabular-nums ${current === id ? MINE : OTHER}`} key={id} onClick={() => onPick(id)} type="button">
                      {i + 1}
                    </button>
                  ))}
                </div>
              ),
            )}
          </div>
        </PanelSection>
      ))}
    </>
  );
}
