import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("./ModelStage", () => ({
  ModelStage: ({ file, side }: { file: string | null; side: string }) => <div data-file={file ?? ""} data-side={side} data-testid="stage" />,
}));

import { ObjectViewerPage } from "./ObjectViewerPage";
import { objectsHref } from "../consts/object-viewer.consts";

afterEach(cleanup);

describe("ObjectViewerPage", () => {
  it("lists only the world's objects by category and shows the chosen one", () => {
    render(<ObjectViewerPage initialModel="car_sedan" only={["car", "car_sedan", "tree"]} />);
    expect(screen.getByTestId("stage").dataset.file).toBe("car_sedan");
    expect(screen.getByRole("button", { name: /Vehicles/ }).getAttribute("aria-expanded")).toBe("true");
    fireEvent.click(screen.getByRole("button", { name: /Plants/ }));
    fireEvent.click(screen.getByRole("button", { name: "tree" }));
    expect(screen.getByTestId("stage").dataset.file).toBe("tree");
  });

  it("steps to the next object and picks a side", () => {
    render(<ObjectViewerPage initialModel="car" only={["car", "car_suv"]} />);
    fireEvent.click(screen.getByRole("button", { name: "Next object" }));
    expect(screen.getByTestId("stage").dataset.file).toBe("car_suv");
    fireEvent.click(screen.getByRole("button", { name: "Back" }));
    expect(screen.getByTestId("stage").dataset.side).toBe("back");
    expect(screen.getByRole("group", { name: "Body paint" })).toBeTruthy();
  });

  it("builds the page link", () => {
    expect(objectsHref("car", ["tree", "car"])).toBe("/objects?model=car&only=car%2Ctree");
    expect(objectsHref(null)).toBe("/objects");
  });
});
