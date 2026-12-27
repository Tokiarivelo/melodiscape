import type { FlyerKind } from "@/engine/ride-seats";

/** The name of each kind of vehicle one can ride. */
export const ROUTE_LABELS: Readonly<Record<string, "nav.route.tour" | "nav.route.car" | "nav.route.cable" | "nav.route.loop" | "nav.route.metro-A" | "nav.route.metro-B" | "nav.route.balloon" | "nav.route.heli" | "nav.route.plane" | "nav.route.boat" | `nav.route.${FlyerKind}`>> = {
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

/** The families of the vehicle panel, in their order; what is in none of them is a craft of a tour. */
export const FAMILIES = [
  { id: "rail", of: ["metro-A", "metro-B", "loop", "cable"] },
  { id: "road", of: ["car"] },
  { id: "air", of: ["heli", "propliner", "jet", "plane", "biplane", "glider", "seaplane", "freighter"] },
  { id: "float", of: ["balloon", "airship", "blimp", "giant", "lifter"] },
  { id: "water", of: ["boat"] },
  { id: "tour", of: [] },
] as const satisfies readonly { readonly id: string; readonly of: readonly string[] }[];
export type FamilyId = (typeof FAMILIES)[number]["id"];

export interface RouteGroup {
  readonly base: string;
  readonly ids: string[];
}

/** The kind of vehicle of a route: `metro-A` for `metro-A-1`. */
export const routeBase = (id: string): string => id.replace(/-\d+$/, "").replace(/^tour-.*/, "tour");

/** The routes grouped by kind of vehicle, in the order of the routes: `metro-A`, `metro-A-1`, `cable`… share a group. */
export function routeGroups(ids: readonly string[]): RouteGroup[] {
  const groups: RouteGroup[] = [];
  for (const id of ids) {
    const base = routeBase(id);
    const group = groups.find((g) => g.base === base);
    if (group) group.ids.push(id);
    else groups.push({ base, ids: [id] });
  }
  return groups;
}

export const familyOf = (base: string): FamilyId => FAMILIES.find((f) => (f.of as readonly string[]).includes(base))?.id ?? "tour";

/** The families this world has, each with its kinds of vehicle. */
export function routeFamilies(ids: readonly string[]): { readonly id: FamilyId; readonly groups: RouteGroup[] }[] {
  const groups = routeGroups(ids);
  return FAMILIES.map(({ id }) => ({ id, groups: groups.filter((g) => familyOf(g.base) === id) })).filter((f) => f.groups.length > 0);
}
