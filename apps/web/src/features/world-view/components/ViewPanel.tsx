"use client";

import type { ReactElement, ReactNode } from "react";
import { FOCUS_RING, Icon, Segmented } from "@/components/ui";
import { useT } from "@/i18n";
import type { NavigationState } from "@/xr/navigation/navigation-controller";
import { VIEW_PRESET_IDS } from "@/xr/navigation/orbit-camera";
import type { WorldHandle } from "@/xr/world-host";
import type { NavigationCommands } from "../hooks/use-navigation-shortcuts";
import { ResetIcon } from "./NavIcons";
import { PANEL_ROW, PanelSection, PanelSwitch } from "./NavPanel";

interface ViewPanelProps {
  state: NavigationState;
  commands: NavigationCommands;
  handle: WorldHandle | null | undefined;
  /** Are there vehicles in this world, and may they be used here? */
  vehicles: boolean;
  /** Riding is offered here. */
  rides: boolean;
  sound: boolean;
  calm: boolean;
  onSound(on: boolean): void;
  onCalm(on: boolean): void;
  /** The keys of this mode. */
  keys: string | null;
  /** What belongs to the world: its sky, its objects, its notes. */
  children?: ReactNode;
}

type Shot = "seat" | "outside" | "cinema";

/** All that is not needed at every moment: where the camera is, the comfort on board, the world, the keys. */
export function ViewPanel({ state, commands, handle, vehicles, rides, sound, calm, onSound, onCalm, keys, children }: ViewPanelProps): ReactElement {
  const t = useT("world");
  const riding = rides && state.mode === "ride";
  const exploring = state.mode === "explore";
  const shot: Shot = state.cinema ? "cinema" : state.chase ? "outside" : "seat";
  const film = (next: Shot): void => {
    if ((next === "cinema") !== (state.cinema === true)) handle?.setRideCinema(next === "cinema");
    if (next !== "cinema" && (next === "outside") !== (state.chase === true)) handle?.setRideChase(next === "outside");
  };
  return (
    <>
      {(riding || exploring || state.mode === "walk" || vehicles) && (
        <PanelSection title={t("nav.group")}>
          {riding && (
            <>
              <Segmented<Shot>
                label={t("nav.group")}
                onChange={film}
                options={[
                  { value: "seat", label: t("nav.cam.seat") },
                  { value: "outside", label: t("nav.cam.outside") },
                  { value: "cinema", label: t("nav.cam.cinema") },
                ]}
                value={shot}
              />
              {state.cinema && <p className="mt-1.5 text-xs text-[var(--mw-text-muted)]">{t("nav.cinemaHint")}</p>}
            </>
          )}
          {exploring && (
            <div aria-label={t("nav.presetsLabel")} className="flex flex-wrap gap-1.5" role="group">
              {VIEW_PRESET_IDS.map((id, i) => (
                <button
                  aria-pressed={state.preset === id}
                  className={`h-10 rounded-full border px-3.5 ${FOCUS_RING} ${state.preset === id ? "border-transparent bg-[var(--mw-primary)] text-[var(--mw-on-primary)]" : "border-[var(--mw-border-strong)] hover:bg-[var(--mw-surface-2)]"}`}
                  key={id}
                  onClick={() => commands.selectPreset(id)}
                  title={`${i + 1}`}
                  type="button"
                >
                  {t(`preset.${id}`)}
                </button>
              ))}
            </div>
          )}
          <div className="mt-1">
            {vehicles && !riding && (
              <button className={PANEL_ROW} onClick={() => handle?.seeVehicle()} type="button">
                <Icon name="train" size={16} />
                {t("nav.seeVehicle")}
              </button>
            )}
            {state.mode !== "cinematic" && (
              <button className={PANEL_ROW} onClick={commands.reset} title="R" type="button">
                <ResetIcon className="h-4 w-4" />
                {t(exploring ? "nav.reset" : "nav.walkReset")}
              </button>
            )}
          </div>
        </PanelSection>
      )}
      {riding && (
        <PanelSection title={t("nav.rideSection")}>
          <PanelSwitch label={t("nav.rideSound")} on={sound} onChange={onSound} />
          <PanelSwitch label={t("nav.rideCalm")} on={calm} onChange={onCalm} />
        </PanelSection>
      )}
      {children && <PanelSection title={t("nav.worldSection")}>{children}</PanelSection>}
      {keys && (
        <div className="[@media(pointer:coarse)]:hidden">
          <PanelSection icon={<Icon name="keyboard" size={16} />} title={t("nav.keys")}>
            <p className="text-xs text-[var(--mw-text-muted)]">{keys}</p>
          </PanelSection>
        </div>
      )}
    </>
  );
}
