import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("./ModelStage", () => ({
  ModelStage: ({ file, side }: { file: string | null; side: string }) => <div data-file={file ?? ""} data-side={side} data-testid="stage" />,
}));

import { ObjectViewerPage } from "./ObjectViewerPage";
import { objectsHref, safeBackHref } from "../consts/object-viewer.consts";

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

  it("links back to the world it was opened from, or to the library", () => {
    render(<ObjectViewerPage backHref="/play/demo?template=x" initialModel="car" only={null} />);
    expect(screen.getByRole("link", { name: /Back to the world/ }).getAttribute("href")).toBe("/play/demo?template=x");
    cleanup();
    render(<ObjectViewerPage initialModel="car" only={null} />);
    expect(screen.getByRole("link", { name: /Back to the library/ }).getAttribute("href")).toBe("/");
  });

  it("only goes back to a page of this site", () => {
    expect(safeBackHref("/play/abc?template=1")).toBe("/play/abc?template=1");
    for (const bad of ["//evil.example", "https://evil.example", "javascript:alert(1)", "/\\evil", "play", "", null, "/a\nb"]) {
      expect(safeBackHref(bad)).toBeNull();
    }
  });

  it("builds the page link", () => {
    expect(objectsHref("car", ["tree", "car"])).toBe("/objects?model=car&only=car%2Ctree");
    expect(objectsHref(null)).toBe("/objects");
    expect(objectsHref("car", undefined, "/play/demo?t=1")).toBe("/objects?model=car&from=%2Fplay%2Fdemo%3Ft%3D1");
  });
});
