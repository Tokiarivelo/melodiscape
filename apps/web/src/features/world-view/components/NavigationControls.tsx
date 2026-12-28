"use client";

import { useEffect, useId, useRef, useState, type ReactElement, type ReactNode } from "react";
import { FOCUS_RING, Icon } from "@/components/ui";
import { useT } from "@/i18n";
import { GLASS_PILL } from "@/lib/glass";
import type { WorldHandle } from "@/xr/world-host";
import { PilotHud } from "./PilotHud";
import { TouchPad } from "./TouchPad";
import { WALK_MAP_ID, WalkMap, mapPoint } from "./WalkMap";
import { DoorIcon, WheelIcon, ExploreIcon, PegmanIcon, TrainIcon } from "./NavIcons";
import { NavPanel, PANEL_ROW } from "./NavPanel";
import { FamilyIcon, useRouteName, VehiclePanel } from "./VehiclePanel";
import { ViewPanel } from "./ViewPanel";
import { FluidityTest } from "./FluidityTest";
import { withoutKey } from "../lib/keys-help";
import type { NavigationState } from "@/xr/navigation/navigation-controller";
import type { NavigationCommands } from "../hooks/use-navigation-shortcuts";

interface NavigationControlsProps {
  state: NavigationState;
  commands: NavigationCommands;
  handle?: WorldHandle | null;
  /** What belongs to the world in the panel of the view: its sky, its objects, its notes. */
  children?: ReactNode;
  /** Rows shown under the bar (what to do with the notes). */
  rows?: ReactNode;
  /**
   * The navigation modes offered; set, the dock has only those buttons: no ride, vehicle, follow camera, route or ride
   * sound controls. Unset: everything the world has (the player).
   */
  navModes?: readonly NavMode[];
}

/** A navigation mode a host may restrict the dock to. */
export type NavMode = "explore" | "walk";

/** One height and one look for all that stands in the bar. */
const PILL = `inline-flex h-10 shrink-0 items-center gap-2 px-3.5 text-sm text-[var(--mw-text)] hover:bg-[var(--mw-surface-2)] ${GLASS_PILL} ${FOCUS_RING}`;
const MODE = `inline-flex h-8 min-w-9 items-center justify-center gap-2 rounded-full px-2.5 text-sm transition-colors duration-[var(--mw-dur-fast)] max-sm:h-9 max-sm:min-w-10 ${FOCUS_RING}`;
const HERE = "bg-[var(--mw-primary)] font-medium text-[var(--mw-on-primary)]";
/** What to do now: at most one or two, beside the bar. */
const DEED = `inline-flex h-10 shrink-0 items-center gap-2 rounded-full bg-[var(--mw-primary)] px-4 text-sm font-medium text-[var(--mw-on-primary)] shadow-lg hover:bg-[var(--mw-primary-hover)] ${FOCUS_RING}`;
/** The keys are shown this long when a mode begins (ms); they stay in the panel of the view. */
const HINT_MS = 9000;

/** The keys of a mode, for as long as one needs to read them. */
function NavHint({ text, wide }: { text: string; /** Nothing stands on its left. */ wide: boolean }): ReactElement {
  const [read, setRead] = useState<string | null>(null);
  useEffect(() => {
    const timer = setTimeout(() => setRead(text), HINT_MS);
    return () => clearTimeout(timer);
  }, [text]);
  return (
    <p className={`max-w-2xl rounded-lg bg-black/45 px-3 py-1 text-left text-xs text-[var(--mw-text)] backdrop-blur transition-opacity duration-700 motion-reduce:transition-none max-md:hidden [@media(pointer:coarse)]:hidden ${wide ? "" : "ml-32"} ${read === text ? "opacity-0" : ""}`}>
      {text}
    </p>
  );
}

/**
 * The bar over the world, in one row: where one is (explore, walk, ride), what one rides, the view, and what one can do at this moment. Everything else is in one of
 * its two panels, the vehicles by family and the view with its settings. Siblings of the canvas: they never move the camera.
 */
export function NavigationControls({
  state,
  commands,
  handle,
  children,
  rows,
  navModes,
}: NavigationControlsProps) {
  const t = useT("world");
  const exploring = state.mode === "explore";
  const walking = state.mode === "walk";
  const riding = state.mode === "ride";
  const offers = (mode: NavMode): boolean =>
    !navModes || navModes.includes(mode);
  const full = !navModes; // vehicles and rides only exist in the unrestricted dock
  // What F and the door button do here.
  const stand = state.canStand ? t(state.standing ? "nav.sit" : "nav.stand") : null;
  const routes = full ? (handle?.rideRoutes?.() ?? []) : []; // the trains of this world (none in a world without a metro)
  const [testing, setTesting] = useState(false);
  const pressed = useRef<{ x: number; y: number } | null>(null);
  const suppressClick = useRef(false);
  const lastLandingPoint = useRef<{ x: number; y: number } | null>(null);
  const [drag, setDrag] = useState<{ x: number; y: number } | null>(null);
  const [swingAngle, setSwingAngle] = useState(0);
  const [calm, setCalm] = useState(false);
  // One panel at a time, and only in the mode it was opened in.
  const [panel, setPanel] = useState<{ readonly of: "vehicles" | "view"; readonly mode: string } | null>(null);
  const open = panel && panel.mode === `${state.mode}${state.piloting ?? ""}` ? panel.of : null;
  const toggle = (of: "vehicles" | "view"): void => setPanel(open === of ? null : { of, mode: `${state.mode}${state.piloting ?? ""}` });
  const panelId = useId();
  const bar = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const button = bar.current?.querySelector<HTMLButtonElement>(`[data-opens=${open}]`);
    const onKey = (e: KeyboardEvent): void => {
      if (e.key !== "Escape") return;
      setPanel(null);
      button?.focus();
    };
    const onDown = (e: PointerEvent): void => {
      if (bar.current && !bar.current.contains(e.target as Node)) setPanel(null);
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("pointerdown", onDown);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("pointerdown", onDown);
    };
  }, [open]);
  const nameOf = useRouteName();
  /** The mode one is in has its name; the others too where there is room, and nothing else to read. */
  const labelOf = (here: boolean): string => (here ? (riding ? "max-lg:sr-only" : "") : riding ? "sr-only" : "max-md:sr-only");
  const routeId = riding ? (handle?.rideRoute?.() ?? null) : null;
  const mine = routeId ? nameOf(routeId, routes) : null;
  const keys = exploring ? t("nav.hint") : walking ? t("nav.walkHint") : full && riding ? state.standing ? t("nav.standHint") : state.canStand ? t("nav.rideHint") : withoutKey(t("nav.rideHint"), "F") : null;
  // Ride sound is on unless the system asks for reduced motion (the host applies the same default).
  const [rideSound, setRideSound] = useState(
    () =>
      typeof matchMedia !== "function" ||
      !matchMedia("(prefers-reduced-motion: reduce)").matches,
  );

  // The Walk button is also the pegman: a click toggles the mode, a press and move (> 6 px) starts a drag, and the
  // walk mode only starts at the drop, so a simple click is unchanged.
  useEffect(() => {
    const move = (e: PointerEvent): void => {
      const p = pressed.current;
      if (!p || Math.hypot(e.clientX - p.x, e.clientY - p.y) < 6) return;
      pressed.current = null;
      suppressClick.current = true;
      setDrag({ x: e.clientX, y: e.clientY });
      if (handle) {
        const over = document.elementFromPoint(e.clientX, e.clientY);
        const on3d =
          over instanceof HTMLCanvasElement && over.id !== WALK_MAP_ID;
        if (on3d) lastLandingPoint.current = { x: e.clientX, y: e.clientY };
        handle.showLanding(on3d ? { x: e.clientX, y: e.clientY } : null);
      }
    };
    const end = (): void => {
      pressed.current = null;
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
    return () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
    };
  }, [handle]);

  // Pegman: drag the little person over the 3D world with swinging motion; the view only changes at the drop.
  useEffect(() => {
    if (!drag || !handle) return;
    let lastX = drag.x;
    let lastTime = performance.now();
    let vx = 0;
    let angle = 0;
    let angularVel = 0;
    let raf = 0;

    const move = (e: PointerEvent): void => {
      const now = performance.now();
      const dt = Math.max(0.001, (now - lastTime) / 1000);
      const instantVx = (e.clientX - lastX) / dt;
      vx = vx * 0.35 + instantVx * 0.65;
      lastX = e.clientX;
      lastTime = now;

      setDrag({ x: e.clientX, y: e.clientY });
      // The landing circle follows the pointer over the 3D view only (not over the map or the buttons).
      const over = document.elementFromPoint(e.clientX, e.clientY);
      const on3d = over instanceof HTMLCanvasElement && over.id !== WALK_MAP_ID;
      if (on3d) lastLandingPoint.current = { x: e.clientX, y: e.clientY };
      handle.showLanding(on3d ? { x: e.clientX, y: e.clientY } : null);
    };

    let prevFrame = performance.now();
    const updatePhysics = (frameTime: number): void => {
      const dt = Math.min(
        0.04,
        Math.max(0.001, (frameTime - prevFrame) / 1000),
      );
      prevFrame = frameTime;

      // Friction on velocity if pointer is stationary
      vx *= Math.exp(-6 * dt);

      // Target tilt: moving right swings legs to the left (negative angle)
      const targetTilt = -Math.max(-28, Math.min(28, vx * 0.055));
      // Subtle idle dangle sway while suspended
      const sway =
        Math.sin(frameTime * 0.008) * Math.min(8, Math.abs(vx) * 0.01 + 3.5);
      const target = targetTilt + sway;

      // Damped harmonic oscillator (pendulum)
      const springK = 38;
      const damping = 9;
      const accel = (target - angle) * springK;
      angularVel += accel * dt;
      angularVel -= angularVel * damping * dt;
      angle += angularVel * dt;

      setSwingAngle(angle);
      raf = requestAnimationFrame(updatePhysics);
    };
    raf = requestAnimationFrame(updatePhysics);

    const up = (e: PointerEvent): void => {
      // Dropped on the 3D view (not on a button or a panel): land there and start the walk mode.
      const over = document.elementFromPoint(e.clientX, e.clientY);
      if (over instanceof HTMLCanvasElement && over.id === WALK_MAP_ID) {
        const p = mapPoint(handle, over, e.clientX, e.clientY);
        if (p) handle.landAtMap(p.x, p.z);
      } else if (over instanceof HTMLCanvasElement) {
        handle.landAt(e.clientX, e.clientY);
      } else if (lastLandingPoint.current) {
        handle.landAt(lastLandingPoint.current.x, lastLandingPoint.current.y);
      }
      lastLandingPoint.current = null;
      handle.showLanding(null);
      setDrag(null);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    window.addEventListener("pointercancel", up);
    return () => {
      cancelAnimationFrame(raf);
      lastLandingPoint.current = null;
      handle.showLanding(null);
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
      window.removeEventListener("pointercancel", up);
    };
  }, [drag !== null, handle]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <>
      {testing && handle && <FluidityTest handle={handle} mode={state.mode} modes={(["explore", "walk", "ride"] as const).filter((m) => (m === "ride" ? full && routes.length > 0 : offers(m)))} onClose={() => setTesting(false)} />}
      {(walking || drag) && handle && (
        <WalkMap dragging={drag !== null} handle={handle} />
      )}
      {full && handle && !drag && (walking || (riding && !state.cinema)) && (
        <TouchPad
          chase={state.chase === true}
          handle={handle}
          mode={walking ? "walk" : "ride"}
          piloting={state.piloting}
          stand={stand}
          standing={state.standing === true}
        />
      )}
      {full && handle && riding && state.piloting && <PilotHud canStand={state.canStand === true} handle={handle} piloting={state.piloting} />}
      {drag && (
        <div
          className="pointer-events-none fixed z-30 text-[var(--mw-accent)] drop-shadow-lg"
          style={{
            left: drag.x,
            top: drag.y,
            transform: `translate(-50%, -100%) rotate(${swingAngle.toFixed(1)}deg)`,
            transformOrigin: "50% 15%",
          }}
        >
          <PegmanIcon className="h-10 w-10" />
        </div>
      )}
      <div
        aria-label={t("nav.group")}
        className={`pointer-events-none absolute left-40 right-44 top-4 flex flex-col items-start gap-2 max-sm:left-3 max-sm:right-3 max-sm:top-16 ${open ? "z-30" : "z-10"}`}
        data-nav-busy={open || testing || riding || state.near ? "" : undefined}
        role="group"
      >
        <div className="relative w-full" ref={bar}>
          <div className="pointer-events-auto flex w-fit max-w-full flex-wrap items-center gap-2 max-sm:gap-1.5">
            <div className={`inline-flex h-10 items-center gap-0.5 p-[3px] max-sm:h-11 ${GLASS_PILL}`}>
              {offers("explore") && !state.piloting && (
                <button aria-pressed={exploring} className={`${MODE} ${exploring ? HERE : "hover:bg-[var(--mw-surface-2)]"}`} onClick={commands.toggleExplore} title={t("nav.explore")} type="button">
                  <ExploreIcon className="h-[18px] w-[18px]" />
                  <span className={labelOf(exploring)}>{t("nav.explore")}</span>
                </button>
              )}
              {offers("walk") && !state.piloting && (
                <button
                  aria-pressed={walking}
                  className={`${MODE} ${walking ? HERE : "hover:bg-[var(--mw-surface-2)]"}`}
                  onClick={() => {
                    if (suppressClick.current) suppressClick.current = false;
                    else commands.toggleWalk();
                  }}
                  onPointerDown={(e) => {
                    if (e.button !== 0) return;
                    suppressClick.current = false;
                    pressed.current = { x: e.clientX, y: e.clientY };
                  }}
                  title={t("nav.pegmanHint")}
                  type="button"
                >
                  <PegmanIcon className="h-[18px] w-[18px]" />
                  <span className={labelOf(walking)}>{t("nav.walk")}</span>
                </button>
              )}
              {full && (routes.length > 0 || riding) && (
                <button aria-pressed={riding} className={`${MODE} ${riding ? HERE : "hover:bg-[var(--mw-surface-2)]"}`} onClick={commands.toggleRide} title={`${t("nav.ride")} (T)`} type="button">
                  <TrainIcon className="h-[18px] w-[18px]" />
                  <span className={labelOf(riding)}>{t("nav.ride")}</span>
                </button>
              )}
            </div>
            {full && riding && routes.length > 1 && (
              <button
                aria-controls={panelId}
                aria-expanded={open === "vehicles"}
                aria-label={mine ? t("nav.vehicleNow", { name: mine.name }) : t("nav.vehicles")}
                className={`${PILL} min-w-0 max-w-56 max-sm:h-11 max-sm:max-w-[calc(100vw-13.75rem)] max-sm:gap-1.5 max-sm:px-3`}
                data-opens="vehicles"
                onClick={() => toggle("vehicles")}
                type="button"
              >
                <FamilyIcon family={mine?.family ?? "rail"} size={18} />
                <span className="truncate">{mine?.name ?? t("nav.vehicles")}</span>
                <Icon name="chevron" size={14} />
              </button>
            )}
            <button
              aria-controls={panelId}
              aria-expanded={open === "view"}
              aria-label={t("nav.viewPanel")}
              className={`${PILL} max-sm:h-11`}
              data-opens="view"
              onClick={() => toggle("view")}
              title={t("nav.viewPanel")}
              type="button"
            >
              <Icon name="sliders" size={18} />
              <span className="max-lg:hidden">{t("nav.view")}</span>
            </button>
            {full && riding && !state.cinema && !state.standing && (
              <button aria-label={t(state.piloting ? "pilot.release" : "pilot.take")} className={state.piloting ? `${PILL} max-sm:h-11` : `${DEED} max-sm:h-11`} onClick={() => handle?.setPiloting(!state.piloting)} title={t(state.piloting ? "pilot.releaseHint" : "pilot.takeHint")} type="button">
                <WheelIcon className="h-[18px] w-[18px]" />
                {state.piloting ? t("pilot.release") : <><span className="max-lg:hidden">{t("pilot.take")}</span><span className="lg:hidden">{t("pilot.takeShort")}</span></>}
              </button>
            )}
            {full && (state.near || state.canLeave) && (
              <button className={`${DEED} max-sm:h-11`} onClick={() => handle?.getInOrOut()} title="F" type="button">
                <DoorIcon className="h-[18px] w-[18px]" />
                {t(state.near ? "pilot.board" : "pilot.leave")}
              </button>
            )}
            {full && state.canStand && (
              // (on a touch screen a round button under the thumb does it)
              <button aria-label={t(state.standing ? "nav.sit" : "nav.stand")} className={`${state.standing ? DEED : PILL} ${state.cinema ? "" : "[@media(pointer:coarse)]:hidden"}`} onClick={() => handle?.setRideStanding(!state.standing)} title={`${t(state.standing ? "nav.sit" : "nav.stand")} (F)`} type="button">
                <PegmanIcon className="h-[18px] w-[18px]" />
                <span className={state.standing ? "" : "max-lg:hidden"}>{t(state.standing ? "nav.sit" : "nav.stand")}</span>
              </button>
            )}
            {routes.length > 0 && state.atStop && (
              <button className={`${PILL} max-sm:h-11`} onClick={() => handle?.getOff()} type="button">
                <DoorIcon className="h-[18px] w-[18px]" />
                {t("nav.getOff")}
              </button>
            )}
          </div>
          {open === "vehicles" && (
            <NavPanel id={panelId} onClose={() => setPanel(null)} title={t("nav.vehicles")}>
              <VehiclePanel
                current={routeId}
                onPick={(id) => {
                  handle?.setRideRoute(id);
                  setPanel(null); // chosen: the world is wanted again
                }}
                routes={routes}
              />
            </NavPanel>
          )}
          {open === "view" && (
            <NavPanel id={panelId} onClose={() => setPanel(null)} title={t("nav.viewPanel")}>
              <ViewPanel
                calm={calm}
                commands={commands}
                handle={handle}
                keys={keys}
                onCalm={(on) => {
                  setCalm(on);
                  handle?.setRideCalm(on);
                }}
                onSound={(on) => {
                  setRideSound(on);
                  handle?.setRideSound(on);
                }}
                rides={full}
                sound={rideSound}
                state={state}
                vehicles={routes.length > 0}
              >
                {children}
              </ViewPanel>
              {handle && <button className={PANEL_ROW} onClick={() => { setPanel(null); setTesting(true); }} type="button"><Icon name="analysis" size={16} />{t("fluid.start")}</button>}
            </NavPanel>
          )}
        </div>
        {rows}
        {!open && keys && !state.cinema && !(state.piloting && !state.standing) && <NavHint text={keys} wide={riding} />}
      </div>
    </>
  );
}
