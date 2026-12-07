import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { entryLabel, InventoryPopover } from "./InventoryPopover";

const ENTRIES = [
  { id: "structures:car:car_sedan", kind: "car", variant: "car_sedan", count: 3 },
  { id: "structures:recipe:shark", kind: "recipe:shark", variant: null, count: 1 },
];

afterEach(cleanup);

describe("InventoryPopover", () => {
  it("names an entry by its kind and variant", () => {
    expect(entryLabel(ENTRIES[0]!)).toBe("car · car sedan");
    expect(entryLabel(ENTRIES[1]!)).toBe("shark");
  });

  it("lists the objects, focuses one and steps through its instances", () => {
    const handle = { objectInventory: vi.fn(() => ENTRIES), focusObject: vi.fn(() => true) };
    render(<InventoryPopover handle={handle} />);
    fireEvent.click(screen.getByRole("button", { name: "Objects" }));
    expect(handle.objectInventory).toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: /car · car sedan/ }));
    expect(handle.focusObject).toHaveBeenLastCalledWith("structures:car:car_sedan", 0);
    fireEvent.click(screen.getByRole("button", { name: "Next object" }));
    expect(handle.focusObject).toHaveBeenLastCalledWith("structures:car:car_sedan", 1);
    fireEvent.click(screen.getByRole("button", { name: "Previous object" }));
    fireEvent.click(screen.getByRole("button", { name: "Previous object" }));
    expect(handle.focusObject).toHaveBeenLastCalledWith("structures:car:car_sedan", -1);
  });

  it("says when the world has no object", () => {
    render(<InventoryPopover handle={{ objectInventory: () => [], focusObject: () => false }} />);
    fireEvent.click(screen.getByRole("button", { name: "Objects" }));
    expect(screen.getByText(/No object in the world yet/)).toBeTruthy();
  });
});
