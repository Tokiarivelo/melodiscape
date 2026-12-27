import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { NavigationControls, routeGroups } from "./NavigationControls";
import { useNavigationShortcuts } from "../hooks/use-navigation-shortcuts";

afterEach(cleanup);

function commands() {
  return { toggleExplore: vi.fn(), toggleWalk: vi.fn(), toggleRide: vi.fn(), selectPreset: vi.fn(), reset: vi.fn() };
}

describe("NavigationControls", () => {
  it("shows only the Explore toggle in the cinematic mode, reporting aria-pressed", () => {
    const c = commands();
    render(
      <NavigationControls
        commands={c}
        state={{ mode: "cinematic", preset: null }}
      />,
    );
    const toggle = screen.getByRole("button", { name: "Explore" });
    expect(toggle.getAttribute("aria-pressed")).toBe("false");
    expect(screen.queryByRole("button", { name: "Top" })).toBeNull();
    fireEvent.click(toggle);
    expect(c.toggleExplore).toHaveBeenCalledOnce();
  });

  it("offers presets and reset in the explore mode, marking the selected preset", () => {
    const c = commands();
    render(
      <NavigationControls
        commands={c}
        state={{ mode: "explore", preset: "staff" }}
      />,
    );
    expect(
      screen
        .getByRole("button", { name: "Explore" })
        .getAttribute("aria-pressed"),
    ).toBe("true");
    expect(
      screen
        .getByRole("button", { name: "Staff" })
        .getAttribute("aria-pressed"),
    ).toBe("true");
    expect(
      screen.getByRole("button", { name: "City" }).getAttribute("aria-pressed"),
    ).toBe("false");
    fireEvent.click(screen.getByRole("button", { name: "City" }));
    fireEvent.click(screen.getByRole("button", { name: "Reset view" }));
    expect(c.selectPreset).toHaveBeenCalledWith("city");
    expect(c.reset).toHaveBeenCalledOnce();
  });

  it("keeps only the mode buttons on a phone and opens the rest behind More", () => {
    render(<NavigationControls commands={commands()} state={{ mode: "explore", preset: "staff" }} />);
    const more = screen.getByRole("button", { name: "More" });
    const panel = document.getElementById(more.getAttribute("aria-controls") ?? "");
    expect(more.className).toContain("sm:hidden");
    expect(more.getAttribute("aria-expanded")).toBe("false");
    expect(panel?.className).toMatch(/(^| )hidden( |$)/);
    expect(panel?.className).toContain("sm:contents");
    expect(panel?.contains(screen.getByRole("button", { name: "City" }))).toBe(true);
    expect(panel?.contains(screen.getByRole("button", { name: "Explore" }))).toBe(false);
    fireEvent.click(more);
    expect(screen.getByRole("button", { name: "Less" }).getAttribute("aria-expanded")).toBe("true");
    expect(panel?.className).not.toMatch(/(^| )hidden( |$)/);
  });

  it("shows landing circle and triggers landAt on drop over the 3D canvas", () => {
    const c = commands();
    const handle = {
      showLanding: vi.fn(),
      landAt: vi.fn(),
      landAtMap: vi.fn(),
      walkMap: vi.fn().mockReturnValue(null),
    } as unknown as Parameters<typeof NavigationControls>[0]["handle"];

    const canvas = document.createElement("canvas");
    document.body.appendChild(canvas);
    const original = document.elementFromPoint;
    document.elementFromPoint = () => canvas;

    render(
      <NavigationControls
        commands={c}
        handle={handle}
        state={{ mode: "explore", preset: null }}
      />,
    );

    const walk = screen.getByRole("button", { name: "Walk" });
    fireEvent.pointerDown(walk, { clientX: 100, clientY: 100, button: 0 });
    fireEvent.pointerMove(window, { clientX: 150, clientY: 150 });

    expect(handle?.showLanding).toHaveBeenCalledWith({ x: 150, y: 150 });

    fireEvent.pointerUp(window, { clientX: 150, clientY: 150 });
    expect(handle?.landAt).toHaveBeenCalledWith(150, 150);
    expect(handle?.showLanding).toHaveBeenCalledWith(null);

    document.body.removeChild(canvas);
    if (original) document.elementFromPoint = original;
    else delete (document as { elementFromPoint?: unknown }).elementFromPoint;
  });
});

function Harness({
  c,
  enabled = true,
}: {
  c: ReturnType<typeof commands>;
  enabled?: boolean;
}) {
  useNavigationShortcuts(c, enabled);
  return <input aria-label="text" />;
}

describe("useNavigationShortcuts", () => {
  it("maps N, R and 1–4, ignoring modifiers and repeats", () => {
    const c = commands();
    render(<Harness c={c} />);
    fireEvent.keyDown(window, { code: "KeyN" });
    fireEvent.keyDown(window, { code: "KeyR" });
    fireEvent.keyDown(window, { code: "Digit4" });
    fireEvent.keyDown(window, { code: "KeyN", ctrlKey: true });
    fireEvent.keyDown(window, { code: "KeyN", repeat: true });
    fireEvent.keyDown(window, { code: "KeyN", shiftKey: true }); // Shift+N is the next song
    expect(c.toggleExplore).toHaveBeenCalledOnce();
    expect(c.reset).toHaveBeenCalledOnce();
    expect(c.selectPreset).toHaveBeenCalledWith("top");
    expect(c.selectPreset).toHaveBeenCalledOnce();
  });

  it("does not fire from a text input or while disabled (VR)", () => {
    const c = commands();
    const { rerender } = render(<Harness c={c} />);
    fireEvent.keyDown(screen.getByLabelText("text"), { code: "KeyN" });
    expect(c.toggleExplore).not.toHaveBeenCalled();
    rerender(<Harness c={c} enabled={false} />);
    fireEvent.keyDown(window, { code: "KeyN" });
    expect(c.toggleExplore).not.toHaveBeenCalled();
  });

  it("offers a Walk toggle that reports its state and a way back to the start", () => {
    const c = commands();
    const { rerender } = render(<NavigationControls commands={c} state={{ mode: "cinematic", preset: null }} />);
    const walk = screen.getByRole("button", { name: "Walk" });
    expect(walk.getAttribute("aria-pressed")).toBe("false");
    fireEvent.click(walk);
    expect(c.toggleWalk).toHaveBeenCalledOnce();
    rerender(<NavigationControls commands={c} state={{ mode: "walk", preset: null }} />);
    expect(screen.getByRole("button", { name: "Walk" }).getAttribute("aria-pressed")).toBe("true");
    expect(screen.queryByRole("button", { name: "Top" })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Back to start" }));
    expect(c.reset).toHaveBeenCalledOnce();
  });
});

describe("routeGroups (R8.3)", () => {
  it("groups the trains of a line, the cabins and the cars by kind, in route order", () => {
    expect(routeGroups(["metro-A", "metro-A-1", "metro-B", "cable", "cable-1", "car", "car-1", "tour-0", "tour-1"])).toEqual([
      { base: "metro-A", ids: ["metro-A", "metro-A-1"] },
      { base: "metro-B", ids: ["metro-B"] },
      { base: "cable", ids: ["cable", "cable-1"] },
      { base: "car", ids: ["car", "car-1"] },
      { base: "tour", ids: ["tour-0", "tour-1"] },
    ]);
  });
});

describe("NavigationControls navModes", () => {
  const handle = () => ({
    rideRoutes: () => ["metro-A", "metro-B", "car-1", "car-2"],
    seeVehicle: vi.fn(),
    getOff: vi.fn(),
    setRideChase: vi.fn(),
    setRideCinema: vi.fn(),
    setRideStanding: vi.fn(),
    holdKey: vi.fn(),
    moveStick: vi.fn(),
    setPiloting: vi.fn(),
    getInOrOut: vi.fn(),
    pilotDials: vi.fn(() => ({ class: "road", kmh: 72, altitude: null, heading: 90 })),
    setRideRoute: vi.fn(),
    setRideSound: vi.fn(),
    setRideCalm: vi.fn(),
    showLanding: vi.fn(),
    landAt: vi.fn(),
    landAtMap: vi.fn(),
  });
  const names = () => screen.queryAllByRole("button").map((b) => b.textContent ?? "");

  it("keeps vehicles and routes in the default dock", () => {
    render(<NavigationControls commands={commands()} handle={handle() as never} state={{ mode: "explore", preset: "staff" }} />);
    expect(screen.getByRole("button", { name: "Ride" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "See my vehicle" })).toBeTruthy();
    expect(screen.getAllByRole("button", { name: /Car \d/ }).length).toBeGreaterThan(0);
  });

  it("offers the wheel and the cabin, with a stick and buttons to hold on a touch screen", () => {
    const h = handle();
    const show = (state: object) => <NavigationControls commands={commands()} handle={h as never} state={{ mode: "ride", preset: null, ...state }} />;
    const { rerender } = render(show({ canStand: true, standing: false }));
    fireEvent.click(screen.getAllByRole("button", { name: "Stand up" }).at(-1)!);
    expect(h.setRideStanding).toHaveBeenCalledWith(true);
    fireEvent.click(screen.getByRole("button", { name: "Take the controls" }));
    expect(h.setPiloting).toHaveBeenCalledWith(true);
    expect(screen.queryByRole("button", { name: "Accelerate" })).toBeNull(); // nothing is driven yet

    rerender(show({ piloting: "road", canLeave: true }));
    const gas = screen.getByRole("button", { name: "Accelerate" });
    fireEvent.pointerDown(gas);
    expect(h.holdKey).toHaveBeenLastCalledWith("KeyW", true);
    fireEvent.pointerUp(gas);
    expect(h.holdKey).toHaveBeenLastCalledWith("KeyW", false);
    fireEvent.click(screen.getAllByRole("button", { name: "Step out" })[0]!);
    expect(h.getInOrOut).toHaveBeenCalled();
    expect(screen.getByTestId("pilot-hud").textContent).toContain("72");

    rerender(show({ piloting: "hover" }));
    fireEvent.pointerDown(screen.getByRole("button", { name: "Up" }));
    expect(h.holdKey).toHaveBeenLastCalledWith("Space", true);
    rerender(show({ cinema: true }));
    expect(screen.queryByTestId("touch-pad")).toBeNull(); // a film needs no hands
  });

  it("the stick gives a direction, never more than its rim, and nothing once the thumb is gone", () => {
    const h = { ...handle(), walkMap: () => null };
    render(<NavigationControls commands={commands()} handle={h as never} state={{ mode: "walk", preset: null, near: true }} />);
    const stick = screen.getByTestId("touch-stick");
    fireEvent.pointerDown(stick, { pointerId: 5, clientX: 100, clientY: 300 });
    fireEvent.pointerMove(stick, { pointerId: 5, clientX: 100, clientY: 100 });
    const [right, forward] = h.moveStick.mock.lastCall!;
    expect(right).toBeCloseTo(0, 6);
    expect(forward).toBeCloseTo(1, 6);
    fireEvent.pointerUp(stick, { pointerId: 5 });
    expect(h.moveStick).toHaveBeenLastCalledWith(0, 0);
    fireEvent.click(screen.getAllByRole("button", { name: "Get in" })[0]!);
    expect(h.getInOrOut).toHaveBeenCalled();
  });

  it("shows only the listed modes: no ride, vehicle, follow camera, route or ride sound", () => {
    render(
      <NavigationControls
        commands={commands()}
        handle={handle() as never}
        navModes={["explore", "walk"]}
        state={{ mode: "explore", preset: "staff", atStop: true, chase: true }}
      />,
    );
    expect(screen.getByRole("button", { name: "Explore" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Walk" })).toBeTruthy();
    const all = names().join("|");
    for (const gone of ["Ride", "vehicle", "Follow", "Line", "Car", "sound", "Get off"]) expect(all).not.toContain(gone);
  });

  it("hides the mode that is not listed and the ride controls while walking", () => {
    render(<NavigationControls commands={commands()} handle={null} navModes={["explore"]} state={{ mode: "walk", preset: null }} />);
    expect(screen.getByRole("button", { name: "Explore" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Walk" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Ride" })).toBeNull();
  });

  it("shows no ride sound toggle even if the camera were riding", () => {
    render(<NavigationControls commands={commands()} handle={handle() as never} navModes={["explore", "walk"]} state={{ mode: "ride", preset: null }} />);
    expect(screen.queryByRole("button", { name: /sound/i })).toBeNull();
  });
});
