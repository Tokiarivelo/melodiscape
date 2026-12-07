import type { ViewerSide } from "@/xr/object-viewer";

/** Fixed views offered under the stage, in this order. */
export const VIEWER_SIDES: readonly ViewerSide[] = ["three-quarter", "front", "back", "left", "right", "top"];

/** Car paints offered for the car bodies (linear RGB, the same family as the world's `CAR_PAINTS`). */
export type PaintId = "silver" | "white" | "black" | "red" | "blue" | "yellow";

export const VIEWER_PAINTS: readonly { readonly id: PaintId; readonly rgb: readonly [number, number, number]; readonly css: string }[] = [
  { id: "silver", rgb: [0.62, 0.64, 0.68], css: "rgb(205 208 214)" },
  { id: "white", rgb: [0.88, 0.88, 0.86], css: "rgb(241 241 238)" },
  { id: "black", rgb: [0.2, 0.2, 0.22], css: "rgb(124 124 130)" },
  { id: "red", rgb: [0.68, 0.07, 0.07], css: "rgb(216 75 75)" },
  { id: "blue", rgb: [0.1, 0.2, 0.55], css: "rgb(89 124 196)" },
  { id: "yellow", rgb: [0.92, 0.68, 0.08], css: "rgb(246 216 80)" },
];

/** Page of the object viewer; `model` preselects a file, `only` keeps the files of a world (comma separated). */
export const OBJECTS_ROUTE = "/objects";

/** Where the page's back link goes when it was not opened from a world: the library. */
export const LIBRARY_ROUTE = "/";

/**
 * Link to the object viewer page for a model, optionally limited to the files present in a world; `from` is the page to
 * go back to (the world's path and query).
 */
export function objectsHref(model: string | null, only?: readonly string[], from?: string): string {
  const q = new URLSearchParams();
  if (model) q.set("model", model);
  if (only && only.length > 0) q.set("only", [...only].sort().join(","));
  if (from) q.set("from", from);
  const s = q.toString();
  return s ? `${OBJECTS_ROUTE}?${s}` : OBJECTS_ROUTE;
}

/**
 * The back link of the page from its `from` parameter: only a path of this site (`/play/…`), never another origin
 * (`//host`, `https://…`, `javascript:`), so the parameter cannot send the visitor elsewhere. Null when it is not one.
 */
export function safeBackHref(from: string | null | undefined): string | null {
  if (!from || from.length > 2000) return null;
  if (!from.startsWith("/") || from.startsWith("//") || from.startsWith("/\\")) return null;
  if (/[\u0000-\u001f\\]/.test(from)) return null;
  return from;
}
