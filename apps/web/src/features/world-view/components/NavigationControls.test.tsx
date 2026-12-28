import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { NavigationControls } from "./NavigationControls";
import { routeFamilies, routeGroups } from "../lib/ride-groups";
import { useNavigationShortcuts } from "../hooks/use-navigation-shortcuts";

afterEach(cleanup);

const openView = () => fireEvent.click(screen.getByRole("button", { name: "View and settings" }));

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

  it("offers presets and reset in the panel of the view, marking the selected preset", () => {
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
    expect(screen.queryByRole("button", { name: "Staff" })).toBeNull();
    openView();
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

  it("has a bar of three buttons, and one panel at a time that Escape or a press elsewhere closes", () => {
    render(<NavigationControls commands={commands()} state={{ mode: "explore", preset: "staff" }}><button type="button">Sky</button></NavigationControls>);
    expect(screen.getAllByRole("button")).toHaveLength(3); // explore, walk, view
    const view = screen.getByRole("button", { name: "View and settings" });
    expect(view.getAttribute("aria-expanded")).toBe("false");
    openView();
    expect(view.getAttribute("aria-expanded")).toBe("true");
    expect(document.getElementById(view.getAttribute("aria-controls")!)?.contains(screen.getByRole("button", { name: "Sky" }))).toBe(true);
    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByRole("button", { name: "Sky" })).toBeNull();
    expect(document.activeElement).toBe(view);
    openView();
    fireEvent.pointerDown(document.body);
    expect(screen.queryByRole("button", { name: "Sky" })).toBeNull();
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
    openView();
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

describe("routeFamilies", () => {
  it("puts every kind in its family, in a fixed order, the craft of a tour last", () => {
    expect(routeFamilies(["car", "metro-A", "heli", "car-1", "tour-0", "blimp", "boat", "cable"]).map((f) => [f.id, ...f.groups.map((g) => g.base)])).toEqual([
      ["rail", "metro-A", "cable"], ["road", "car"], ["air", "heli"], ["float", "blimp"], ["water", "boat"], ["tour", "tour"],
    ]);
  });
});

describe("the smoothness test", () => {
  it("visits each mode, says how smooth it was, and comes back", async () => {
    let at = 0;
    let next: FrameRequestCallback | null = null;
    vi.stubGlobal("requestAnimationFrame", (f: FrameRequestCallback) => { next = f; return 1; });
    vi.stubGlobal("cancelAnimationFrame", () => { next = null; });
    const run = (seconds: number, ms: number): void => act(() => {
      for (let end = at + seconds * 1000; at < end; at += ms) {
        const now = next;
        next = null; // each request is answered once
        now?.(at);
      }
    });
    const writeText = vi.fn(async () => {});
    vi.stubGlobal("navigator", Object.assign(Object.create(navigator), { clipboard: { writeText } }));
    const h = { rideRoutes: () => [], setCameraMode: vi.fn(), readings: () => ({ world: "living-city", triangles: 640_000, calls: 80, sharpness: 1.5, screen: 2.75, quality: "low", gpu: "Adreno 610", playing: true }) };
    render(<NavigationControls commands={commands()} handle={h as never} state={{ mode: "cinematic", preset: null }} />);
    openView();
    fireEvent.click(screen.getByRole("button", { name: "Test the smoothness (30 s)" }));
    expect(h.setCameraMode).toHaveBeenLastCalledWith("explore");
    run(10.2, 16.7);
    expect(h.setCameraMode).toHaveBeenLastCalledWith("walk");
    run(10.2, 50);
    expect(h.setCameraMode).toHaveBeenLastCalledWith("cinematic"); // back where one was
    expect(screen.getByText("Smooth · 60 pictures a second")).toBeTruthy();
    expect(screen.getByText("Slow · 20 pictures a second")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Copy the result" }));
    await screen.findByText("Result copied");
    expect(writeText).toHaveBeenCalledWith(expect.stringContaining("walk: 20 fps, slowest 50 ms, 640k triangles, 80 calls, sharpness 1.5"));
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(screen.queryByText("Result copied")).toBeNull();
    vi.unstubAllGlobals();
  });
});

describe("NavigationControls navModes", () => {
  const handle = () => ({
    rideRoutes: () => ["metro-A", "metro-B", "car-1", "car-2"],
    rideRoute: () => "car-2",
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

  it("names the vehicle one rides, and offers the others by family", () => {
    const h = handle();
    render(<NavigationControls commands={commands()} handle={h as never} state={{ mode: "ride", preset: null }} />);
    expect(screen.queryByRole("button", { name: "Line A" })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Car 2: choose another vehicle" }));
    expect(screen.getByRole("group", { name: "Trains and cable cars" }).contains(screen.getByRole("button", { name: "Line B" }))).toBe(true);
    expect(screen.getByRole("button", { name: "Car 2" }).getAttribute("aria-pressed")).toBe("true");
    fireEvent.click(screen.getByRole("button", { name: "Car 1" }));
    expect(h.setRideRoute).toHaveBeenCalledWith("car-1");
    expect(screen.queryByRole("button", { name: "Line B" })).toBeNull(); // chosen: the world again
  });

  it("keeps the camera and the comfort of a ride in the panel of the view", () => {
    const h = handle();
    render(<NavigationControls commands={commands()} handle={h as never} state={{ mode: "ride", preset: null, chase: true }} />);
    openView();
    expect(screen.getByRole("radio", { name: "Outside" }).getAttribute("aria-checked")).toBe("true");
    fireEvent.click(screen.getByRole("radio", { name: "On board" }));
    expect(h.setRideChase).toHaveBeenCalledWith(false);
    expect(h.setRideCinema).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("radio", { name: "Cinema" }));
    expect(h.setRideCinema).toHaveBeenCalledWith(true);
    fireEvent.click(screen.getByRole("switch", { name: "Reduce turns" }));
    expect(h.setRideCalm).toHaveBeenCalledWith(true);
  });

  it("shows the way to one's vehicle to who is not in it", () => {
    const h = handle();
    render(<NavigationControls commands={commands()} handle={h as never} state={{ mode: "explore", preset: "staff" }} />);
    expect(screen.getByRole("button", { name: "Ride" })).toBeTruthy();
    openView();
    fireEvent.click(screen.getByRole("button", { name: "See my vehicle" }));
    expect(h.seeVehicle).toHaveBeenCalled();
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

  it("offers each action once, and speaks of F only where it does something", () => {
    const show = (state: object) => <NavigationControls commands={commands()} handle={{ ...handle(), walkMap: () => null } as never} state={{ mode: "ride", preset: null, ...state }} />;
    const { rerender } = render(show({ piloting: "road", canLeave: true }));
    expect(screen.getAllByRole("button", { name: "Step out" })).toHaveLength(1);
    expect(screen.getByTestId("pilot-hud").textContent).toContain("F step out");
    rerender(show({ piloting: "plane" }));
    expect(screen.getByTestId("pilot-hud").textContent).not.toContain("F stand up");
    rerender(show({ piloting: "plane", canStand: true }));
    expect(screen.getByTestId("pilot-hud").textContent).toContain("F stand up");
    rerender(show({}));
    expect(screen.getByText(/You are alone on board/).textContent).not.toContain("F to get up");
    rerender(show({ mode: "walk", near: true }));
    expect(screen.getAllByRole("button", { name: "Get in" })).toHaveLength(1);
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
    openView();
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
    openView();
    expect(screen.queryByRole("switch", { name: /sound/i })).toBeNull();
  });
});
