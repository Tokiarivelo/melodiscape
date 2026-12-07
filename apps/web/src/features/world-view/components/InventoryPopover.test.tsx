import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { groupInventory, InventoryPopover } from "./InventoryPopover";

afterEach(cleanup);

const ENTRIES = [
  { id: "structures:car", kind: "car", variant: null, count: 2, file: "car" },
  { id: "structures:car:car_sedan", kind: "car", variant: "car_sedan", count: 3, file: "car_sedan" },
  { id: "structures:recipe:shark", kind: "recipe:shark", variant: null, count: 1, file: "shark" },
  { id: "structures:recipe:shark:look1", kind: "recipe:shark", variant: "look1", count: 2, file: "shark" },
  { id: "structures:spike", kind: "spike", variant: null, count: 7, file: null },
];

describe("InventoryPopover", () => {
  it("groups the objects by category and adds up the meshes of one file", () => {
    expect(groupInventory(ENTRIES)).toEqual({
      groups: [
        { category: "vehicles", items: [{ file: "car", count: 2 }, { file: "car_sedan", count: 3 }] },
        { category: "animals", items: [{ file: "shark", count: 3 }] },
      ],
      procedural: 7,
    });
  });

  it("opens each object in the object page, in a new tab, limited to the world's objects", () => {
    const handle = { objectInventory: vi.fn(() => ENTRIES) };
    render(<InventoryPopover handle={handle} />);
    fireEvent.click(screen.getByRole("button", { name: "Objects" }));
    expect(handle.objectInventory).toHaveBeenCalled();
    const sedan = screen.getByRole("link", { name: /car sedan/ });
    expect(sedan.getAttribute("href")).toBe("/objects?model=car_sedan&only=car%2Ccar_sedan%2Cshark&from=%2F"); // back to this page
    expect(sedan.getAttribute("target")).toBe("_blank");
    expect(screen.getByText("Vehicles")).toBeTruthy();
  });

  it("says when the world has no object", () => {
    render(<InventoryPopover handle={{ objectInventory: () => [] }} />);
    fireEvent.click(screen.getByRole("button", { name: "Objects" }));
    expect(screen.getByText(/No object in the world yet/)).toBeTruthy();
  });
});
