"use client";

import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import type { FlyerKind } from "@/engine/ride-seats";
import { useT } from "@/i18n";
import type { WorldHandle } from "@/xr/world-host";
import { PilotHud } from "./PilotHud";
import { TouchPad } from "./TouchPad";
import { WALK_MAP_ID, WalkMap, mapPoint } from "./WalkMap";
import { DoorIcon, WheelIcon, ExploreIcon, MoreIcon, PegmanIcon, ResetIcon, TrainIcon } from "./NavIcons";
import type { NavigationState } from "@/xr/navigation/navigation-controller";
import { VIEW_PRESET_IDS } from "@/xr/navigation/orbit-camera";
import type { NavigationCommands } from "../hooks/use-navigation-shortcuts";

interface NavigationControlsProps {
  state: NavigationState;
  commands: NavigationCommands;
  handle?: WorldHandle | null;
  /** More buttons for the same dock (the View popover), after the navigation ones. */
  children?: ReactNode;
  /** Rows shown above the buttons (the note editor bar). */
  rows?: ReactNode;
  /**
   * The navigation modes offered; set, the dock has only those buttons: no ride, vehicle, follow camera, route or ride
   * sound controls. Unset: everything the world has (the player).
   */
  navModes?: readonly NavMode[];
}

/** A navigation mode a host may restrict the dock to. */
export type NavMode = "explore" | "walk";

const BUTTON =
  "rounded-full border border-white/20 px-4 py-2 text-sm backdrop-blur " +
  "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--mw-accent)]";
const IDLE = "bg-black/50 text-white";
const ACTIVE = "bg-[var(--mw-accent)] text-black";

/**
 * The world dock: every button of the 3D view (explore, walk, presets, reset, View, note editor) in one place above
 * the player bar, centred, like the transport. Siblings of the canvas: they never move the camera.
 */
/** The name of each kind of vehicle one can ride. */
const ROUTE_LABELS: Readonly<Record<string, "nav.route.tour" | "nav.route.car" | "nav.route.cable" | "nav.route.loop" | "nav.route.metro-A" | "nav.route.metro-B" | "nav.route.balloon" | "nav.route.heli" | "nav.route.plane" | "nav.route.boat" | `nav.route.${FlyerKind}`>> = {
  tour: "nav.route.tour",
  car: "nav.route.car",
  cable: "nav.route.cable",
  loop: "nav.route.loop",
  "metro-A": "nav.route.metro-A",
  "metro-B": "nav.route.metro-B",
  balloon: "nav.route.balloon",
  heli: "nav.route.heli",
  plane: "nav.route.plane",
  boat: "nav.route.boat",
  biplane: "nav.route.biplane",
  glider: "nav.route.glider",
  seaplane: "nav.route.seaplane",
  propliner: "nav.route.propliner",
  freighter: "nav.route.freighter",
  jet: "nav.route.jet",
  airship: "nav.route.airship",
  blimp: "nav.route.blimp",
  giant: "nav.route.giant",
  lifter: "nav.route.lifter",
};

/** The route buttons grouped by kind of vehicle, in the order of the routes: `metro-A`, `metro-A-1`, `cable`… share a group. */
export function routeGroups(
  ids: readonly string[],
): Array<{ base: string; ids: string[] }> {
  const groups: Array<{ base: string; ids: string[] }> = [];
  for (const id of ids) {
    const base = id.replace(/-\d+$/, "").replace(/^tour-.*/, "tour");
    const group = groups.find((g) => g.base === base);
    if (group) group.ids.push(id);
    else groups.push({ base, ids: [id] });
  }
  return groups;
}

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
  // One drives or walks in the cabin: folded on every screen. A passenger with a mouse keeps the list of vehicles open.
  const folded = state.piloting || state.standing
    ? { button: "", list: "" }
    : riding
      ? { button: "sm:[@media(pointer:fine)]:hidden", list: "sm:[@media(pointer:fine)]:contents" }
      : { button: "sm:hidden", list: "sm:contents" };
  const routeLabel = (base: string): string => t(ROUTE_LABELS[base] ?? "nav.route.metro-A");
  const offers = (mode: NavMode): boolean =>
    !navModes || navModes.includes(mode);
  const full = !navModes; // vehicles and rides only exist in the unrestricted dock
  // What F and the door button do here.
  const door = state.near ? t("pilot.board") : state.standing ? t("nav.sit") : state.canLeave ? t("pilot.leave") : state.canStand ? t("nav.stand") : null;
  const routes = full ? (handle?.rideRoutes?.() ?? []) : []; // the trains of this world (none in a world without a metro)
  const pressed = useRef<{ x: number; y: number } | null>(null);
  const suppressClick = useRef(false);
  const lastLandingPoint = useRef<{ x: number; y: number } | null>(null);
  const [drag, setDrag] = useState<{ x: number; y: number } | null>(null);
  const [swingAngle, setSwingAngle] = useState(0);
  const [calm, setCalm] = useState(false);
  // Phones (< sm), and any screen while one drives (`folded`): only the mode buttons stay over the world; the rest opens behind "More" (15-render-quality req. 3).
  const [more, setMore] = useState(false);
  const moreId = useId();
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
      {(walking || drag) && handle && (
        <WalkMap dragging={drag !== null} handle={handle} />
      )}
      {full && handle && !drag && (walking || (riding && !state.cinema)) && (
        <TouchPad
          chase={state.chase === true}
          door={door}
          handle={handle}
          mode={walking ? "walk" : "ride"}
          piloting={state.piloting}
          standing={state.standing === true}
        />
      )}
      {full && handle && riding && state.piloting && <PilotHud handle={handle} piloting={state.piloting} />}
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
        className="pointer-events-none absolute left-40 right-36 top-4 z-10 flex flex-col-reverse items-start gap-2 max-sm:left-3 max-sm:right-3 max-sm:top-16"
        role="group"
      >
        {(exploring || walking || (full && riding && !(state.piloting && !state.standing))) && (
          <p className="rounded-lg bg-black/40 px-3 py-1 text-left text-xs text-white/70 backdrop-blur max-md:hidden">
            {riding
              ? t(state.standing ? "nav.standHint" : "nav.rideHint")
              : walking
                ? t("nav.walkHint")
                : t("nav.hint")}
          </p>
        )}
        {rows}
        <div className="pointer-events-auto flex flex-wrap items-center gap-2">
          {offers("explore") && !state.piloting && (
            <button
              aria-pressed={exploring}
              className={`${BUTTON} ${exploring ? ACTIVE : IDLE}`}
              onClick={commands.toggleExplore}
              type="button"
            >
              <ExploreIcon className="mr-1.5 inline h-4 w-4 align-[-2px]" />
              {t("nav.explore")}
            </button>
          )}
          {offers("walk") && !state.piloting && (
            <button
              aria-pressed={walking}
              className={`${BUTTON} ${walking ? ACTIVE : IDLE}`}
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
              <PegmanIcon className="mr-1.5 inline h-4 w-4 align-[-2px]" />
              {t("nav.walk")}
            </button>
          )}
          {full && (routes.length > 0 || riding) && (
            <button
              aria-pressed={riding}
              className={`${BUTTON} ${riding ? ACTIVE : IDLE}`}
              onClick={commands.toggleRide}
              title="T"
              type="button"
            >
              <TrainIcon className="mr-1.5 inline h-4 w-4 align-[-2px]" />
              {t("nav.ride")}
            </button>
          )}
          {full && riding && !state.cinema && (
            <button
              aria-pressed={state.piloting !== undefined}
              className={`${BUTTON} ${state.piloting ? ACTIVE : IDLE}`}
              onClick={() => handle?.setPiloting(!state.piloting)}
              title={t(state.piloting ? "pilot.releaseHint" : "pilot.takeHint")}
              type="button"
            >
              <WheelIcon className="mr-1.5 inline h-4 w-4 align-[-2px]" />
              {t(state.piloting ? "pilot.release" : "pilot.take")}
            </button>
          )}
          {full && (state.near || state.canLeave) && (
            <button
              className={`${BUTTON} ${ACTIVE}`}
              onClick={() => handle?.getInOrOut()}
              title="F"
              type="button"
            >
              <DoorIcon className="mr-1.5 inline h-4 w-4 align-[-2px]" />
              {t(state.near ? "pilot.board" : "pilot.leave")}
            </button>
          )}
          {full && state.canStand && (
            <button
              aria-pressed={state.standing === true}
              className={`${BUTTON} ${state.standing ? ACTIVE : IDLE}`}
              onClick={() => handle?.setRideStanding(!state.standing)}
              type="button"
            >
              <PegmanIcon className="mr-1.5 inline h-4 w-4 align-[-2px]" />
              {t(state.standing ? "nav.sit" : "nav.stand")}
            </button>
          )}
          {routes.length > 0 && state.atStop && (
            <button
              className={`${BUTTON} ${ACTIVE}`}
              onClick={() => handle?.getOff()}
              type="button"
            >
              {t("nav.getOff")}
            </button>
          )}
          <button
            aria-controls={moreId}
            aria-expanded={more}
            className={`${BUTTON} ${more ? ACTIVE : IDLE} ${folded.button}`}
            onClick={() => setMore(!more)}
            type="button"
          >
            <MoreIcon className="mr-1.5 inline h-4 w-4 align-[-2px]" />
            {t(more ? "nav.less" : "nav.more")}
          </button>
          <div
            className={`flex-wrap items-center gap-2 ${folded.list} ${more ? "flex w-full" : "hidden"}`}
            data-testid="nav-more"
            id={moreId}
          >
          {routes.length > 0 && (
            <>
              {!riding && (
                <button
                  className={`${BUTTON} ${IDLE}`}
                  onClick={() => handle?.seeVehicle()}
                  type="button"
                >
                  {t("nav.seeVehicle")}
                </button>
              )}
              <button
                aria-pressed={state.chase === true}
                className={`${BUTTON} ${state.chase ? ACTIVE : IDLE}`}
                onClick={() => handle?.setRideChase(!state.chase)}
                type="button"
              >
                {t("nav.chase")}
              </button>
              <button
                aria-pressed={state.cinema === true}
                className={`${BUTTON} ${state.cinema ? ACTIVE : IDLE}`}
                onClick={() => handle?.setRideCinema(!state.cinema)}
                title={t("nav.cinemaHint")}
                type="button"
              >
                {t("nav.cinema")}
              </button>
            </>
          )}
          {routes.length > 1 && (
            <div
              aria-label={t("nav.rideGroup")}
              className="flex flex-wrap gap-x-4 gap-y-2"
              role="group"
            >
              {routeGroups(routes).map((group) => (
                <div
                  aria-label={routeLabel(group.base)}
                  className="flex flex-wrap gap-2"
                  key={group.base}
                  role="group"
                >
                  {group.ids.map((id, i) => (
                    <button
                      className={`${BUTTON} ${IDLE}`}
                      key={id}
                      onClick={() => {
                        handle?.setRideRoute(id);
                        setMore(false); // chosen: the world is wanted again
                      }}
                      type="button"
                    >
                      {group.ids.length > 1
                        ? `${routeLabel(group.base)} ${i + 1}`
                        : routeLabel(group.base)}
                    </button>
                  ))}
                </div>
              ))}
            </div>
          )}
          {full && riding && (
            <button
              aria-pressed={rideSound}
              className={`${BUTTON} ${rideSound ? ACTIVE : IDLE}`}
              onClick={() => {
                setRideSound(!rideSound);
                handle?.setRideSound(!rideSound);
              }}
              type="button"
            >
              {t("nav.rideSound")}
            </button>
          )}
          {full && riding && (
            <button
              aria-pressed={calm}
              className={`${BUTTON} ${calm ? ACTIVE : IDLE}`}
              onClick={() => {
                setCalm(!calm);
                handle?.setRideCalm(!calm);
              }}
              type="button"
            >
              {t("nav.rideCalm")}
            </button>
          )}
          {(walking || riding) && (
            <button
              className={`${BUTTON} ${IDLE}`}
              onClick={commands.reset}
              type="button"
            >
              <ResetIcon className="mr-1.5 inline h-4 w-4 align-[-2px]" />
              {t("nav.walkReset")}
            </button>
          )}
          {exploring && (
            <>
              <div
                aria-label={t("nav.presetsLabel")}
                className="flex flex-wrap gap-2"
                role="group"
              >
                {VIEW_PRESET_IDS.map((id, i) => (
                  <button
                    aria-pressed={state.preset === id}
                    className={`${BUTTON} ${state.preset === id ? ACTIVE : IDLE}`}
                    key={id}
                    title={`${i + 1}`}
                    onClick={() => commands.selectPreset(id)}
                    type="button"
                  >
                    {t(`preset.${id}`)}
                  </button>
                ))}
              </div>
              <button
                className={`${BUTTON} ${IDLE}`}
                onClick={commands.reset}
                type="button"
              >
                <ResetIcon className="mr-1.5 inline h-4 w-4 align-[-2px]" />
                {t("nav.reset")}
              </button>
            </>
          )}
          {children}
          </div>
        </div>
      </div>
    </>
  );
}
