/**
 * The town base. Every land template stands on the same base as Living City: streets in a grid, lots for the buildings,
 * gardens for the trees, parks for the monuments, built from the centre outwards by the music (`city.ts`). A template
 * puts its own objects on that base by classing them here: a cottage, a manor or a mushroom house is a *building*,
 * a spooky tree or a glow flower a *garden* piece, a crystal field a *monument*.
 *
 * Pure data and pure functions, only the seeded random of the engine is imported (roads and city both read it).
 */
import { hashSeed, mulberry32 } from './prng';
import type { ShapeKind, WorldTemplate } from './types';

export type TownClass = 'building' | 'garden' | 'monument' | 'roadside';

/** Recipes that stand on a lot, a garden spot or in a park of the town base, by recipe name. */
export const TOWN_RECIPE_CLASS: Readonly<Record<string, TownClass>> = {
  // Sunlit Village
  village_cottage: 'building',
  village_tavern: 'building',
  village_chapel: 'building',
  village_windmill: 'building',
  village_well: 'garden',
  // Street and garden furniture (any polished town)
  park_bench: 'roadside',
  market_stall: 'garden',
  flower_planter: 'roadside',
  stone_fountain: 'monument',
  statue_of_liberty: 'monument',
  picket_fence: 'garden',
  village_gate: 'garden',
  rail_fence: 'garden',
  stone_wall: 'garden',
  boxwood_hedge: 'garden',
  // Haunted Hollow
  haunted_manor: 'building',
  spooky_tree: 'garden',
  jack_o_lantern: 'garden',
  gothic_tombstone: 'garden',
  witch_cauldron: 'garden',
  candle_cluster: 'garden',
  iron_gate: 'garden',
  // Enchanted Realm
  castle: 'building',
  wizard_tower: 'building',
  mushroom_house: 'building',
  giant_mushroom: 'garden',
  magic_tree: 'garden',
  glow_flower: 'garden',
  crystal_cluster: 'monument',
  // Street furniture: stands on the sidewalk, facing the road (`city.roadside`).
  billboard: 'roadside',
  road_sign: 'roadside',
  street_sign: 'roadside',
  // City adverts (`scripts/blender/build_ads.py`): a giant LED screen, a hologram kiosk, a Morris column.
  led_screen: 'roadside',
  hologram: 'roadside',
  ad_column: 'roadside',
};

/** The town class of a kind (`recipe:<name>` only), or null. */
export function townClassOf(kind: ShapeKind): TownClass | null {
  return kind.startsWith('recipe:') ? (TOWN_RECIPE_CLASS[kind.slice('recipe:'.length)] ?? null) : null;
}

/** Every kind a template can put in the world: its rules, its scenery and its recipes. */
function kindsOf(template: Pick<WorldTemplate, 'mappings' | 'scenery' | 'recipes'>): ShapeKind[] {
  return [
    ...(template.mappings ?? []).map((m) => m.spawn),
    ...(template.scenery ?? []).map((s) => s.kind),
    ...(template.recipes ?? []).map((r) => `recipe:${r.name}`),
  ];
}

/**
 * A literal city: a rule makes `building`, so notes become towers, cars and traffic (Living City). The default plate
 * template is not one: its buildings and spikes stand in its own zones on the plate (city on the left of the reference
 * image), not on a town grid that would cover the whole plate.
 */
export function templateIsCity(template: Pick<WorldTemplate, 'mappings'> & Partial<Pick<WorldTemplate, 'id'>>): boolean {
  if (template.id !== undefined && templateKeepsPlate({ id: template.id })) return false;
  return (template.mappings ?? []).some((m) => m.spawn === 'building');
}

/** Does the template stand on the town base: a literal city, or buildings of its own (a village, a manor, a realm)? */
export function templateHasTown(template: Pick<WorldTemplate, 'mappings' | 'scenery' | 'recipes'>): boolean {
  return templateIsCity(template) || kindsOf(template).some((k) => townClassOf(k) === 'building');
}

/**
 * Footprint and height of a recipe in the town: a recipe is drawn for a 14 m plate (a cottage is 1.15 m wide); a lot of a
 * town (`TOWN_CELLS` per block) is 0.8 m, so recipes shrink to fit it and keep their proportions.
 */
export const TOWN_RECIPE_SCALE = 0.98;
/** Widest a recipe can be in the town, per class (a lot, a garden spot, a park); a recipe with no class (a ghost, a dragon) is capped like a garden piece. */
export const TOWN_MAX_FOOTPRINT: Readonly<Record<TownClass | 'free', number>> = { building: 0.64, garden: 0.8, monument: 0.92, roadside: 0.56, free: 0.68 };

/** Kinds that move or fly by themselves (clouds, traffic, dragons, ghosts): they keep their own motion and zone, not a patch. */
const NOT_GROUNDED: ReadonlySet<string> = new Set(['cloud', 'car', 'bicycle', 'airplane', 'recipe:dragon', 'recipe:halloween_ghost']);
/** Recipes the town draws itself (`building_<variant>`, `site_*`, `signal_pole`): not objects to place. */
const ENGINE_RECIPE = /^recipe:(building_|site_|signal_pole|zoo_|elephant$|giraffe$|zebra$|lion$)/;

/**
 * The objects of a template that stand where the music puts them: what the open plan (any world that is not a town or
 * a reef: a sky of floating islands, a space of planets, an air show) lays out in patches over the whole world.
 */
export function groundedKindsOf(template: Pick<WorldTemplate, 'mappings' | 'scenery' | 'recipes' | 'zones'>): ShapeKind[] {
  // A kind the author gave a zone to stays in its zone: the base only lays out what the template left free.
  const zoned = new Set((template.zones ?? []).map((z) => z.kind));
  return [...new Set(kindsOf(template))].filter((k) => !NOT_GROUNDED.has(k) && !ENGINE_RECIPE.test(k) && !zoned.has(k));
}

/** The default template keeps its plate: the square dark plate with glowing cracks is the look of the reference image. */
export const PLATE_TEMPLATE_ID = 'neon-nocturne';

/**
 * Does the world stand on a plate? Only the default template does. Every other world stands on the ground of its
 * environment, which runs to the horizon (with the hills and the objects of the horizon), not on a slab.
 */
export function templateKeepsPlate(template: Pick<WorldTemplate, 'id'>): boolean {
  return template.id === PLATE_TEMPLATE_ID;
}

/** Lots per block side: a literal city packs 4 small lots per side (`city.ts`), a town 2 lots twice as wide. */
export const TOWN_CELLS = 2;
/** How much bigger the built-in trees and bushes are in a town than in a literal city, to stand next to its houses. */
export const TOWN_GARDEN_GROW = 1.35;

/** Size factor of the built-in garden pieces (trees, bushes) of a template: 1 in a literal city, `TOWN_GARDEN_GROW` in a town. */
export function gardenGrowOf(template: Pick<WorldTemplate, 'mappings'>): number {
  return templateIsCity(template) ? 1 : TOWN_GARDEN_GROW;
}

/** Size of one metre of a town in units of the plate: a lot of 0.8 is 20 m wide. */
export const TOWN_METRE = 0.04;

/** One of the houses a building recipe may be in a town: its model, its real size in metres and how often it is met. */
export interface TownHouse {
  readonly file: string;
  /** Longest side on the ground (yard included) and height, metres. */
  readonly side: number;
  readonly high: number;
  /** How gladly the dealer takes it; 0: a landmark, standing only at `at`. */
  readonly share: number;
  /** Landmarks: where they stand in the ranking of the lots (0 the middle of the town, 1 its edge), one in each place. */
  readonly at?: readonly number[];
  /** The model brings its own fence or railings: no plot fence round it (`LotFences`). */
  readonly fenced?: true;
}

/**
 * The houses behind a building recipe of a town. The first is the recipe's own model; the place in the list is the variant number
 * (`MODEL_VARIANTS`, `SpawnRecord.variant`), so lines are only added at the end. Sizes: `scripts/blender/tools/dims.cjs`.
 */
export const TOWN_HOUSES: Readonly<Record<string, readonly TownHouse[]>> = {
  // Haunted Hollow (`scripts/blender/build_hollow.py`): the manor is met twice in a whole town.
  'recipe:haunted_manor': [
    { file: 'haunted_manor', side: 18.35, high: 20.89, share: 0, at: [0.12, 0.7] },
    { file: 'haunted_cottage', side: 15.96, high: 9.05, share: 5, fenced: true },
    { file: 'haunted_gothic', side: 16.28, high: 13.11, share: 4, fenced: true },
    { file: 'haunted_townhouse', side: 14, high: 16.09, share: 0, at: [0.01, 0.15, 0.33, 0.5, 0.66, 0.83], fenced: true }, // its painted advert is noticed at once
    { file: 'haunted_terrace', side: 18.45, high: 14.65, share: 5, fenced: true },
    { file: 'haunted_inn', side: 16.53, high: 14.49, share: 3 },
    { file: 'haunted_chapel', side: 20.01, high: 14.9, share: 0, at: [0.03, 0.42, 0.88] },
    { file: 'haunted_greenhouse', side: 15.6, high: 11.53, share: 1.5 },
    { file: 'haunted_watchtower', side: 13.05, high: 20.71, share: 0, at: [0.24, 0.56, 0.8, 0.98] },
    { file: 'haunted_stockhouse', side: 15.68, high: 16.12, share: 5, fenced: true },
  ],
};

/** Factor on a footprint of a full lot (`TOWN_MAX_FOOTPRINT.building`) that gives a house its real size. */
export function houseScale(house: TownHouse): number {
  return (house.side * TOWN_METRE) / TOWN_MAX_FOOTPRINT.building;
}

/** Two houses of one type never stand nearer than this (plate units, 45 m) while another type is left, and seldom nearer than the second. */
export const HOUSE_NEVER_WITHIN = 1.8;
const HOUSE_SELDOM_WITHIN = 5;

const DEALS = new WeakMap<object, Map<string, Uint8Array>>();

/**
 * Which house of `TOWN_HOUSES[kind]` stands on each lot of a town: landmarks first, then, from the middle outwards, the type whose twin is
 * the farthest away and that was met the least. Pure in the lots, dealt once for a town; `null`: the recipe has one model only.
 */
export function dealHouses(kind: ShapeKind, lots: readonly { readonly x: number; readonly z: number }[]): Uint8Array | null {
  const houses = TOWN_HOUSES[kind];
  if (!houses) return null;
  const known = DEALS.get(lots) ?? new Map<string, Uint8Array>();
  DEALS.set(lots, known);
  const before = known.get(kind);
  if (before) return before;
  const deal = new Uint8Array(lots.length);
  const count = houses.map(() => 0);
  const taken = new Set<number>();
  const near = (v: number, i: number): number => {
    let best = Infinity;
    for (const j of taken) if (deal[j] === v) best = Math.min(best, Math.hypot(lots[j]!.x - lots[i]!.x, lots[j]!.z - lots[i]!.z));
    return best;
  };
  const put = (v: number, i: number): void => {
    deal[i] = v;
    count[v] = count[v]! + 1;
    taken.add(i);
  };
  houses.forEach((h, v) =>
    h.at?.forEach((rank) => {
      let i = Math.min(lots.length - 1, Math.floor(rank * lots.length));
      while (i >= 0 && taken.has(i)) i -= 1;
      if (i >= 0 && near(v, i) >= HOUSE_NEVER_WITHIN) put(v, i); // a hamlet of ten lots has one of each at most
    }),
  );
  const rng = mulberry32(hashSeed(lots.length, `houses:${kind}:${lots[0]?.x.toFixed(3)}:${lots[0]?.z.toFixed(3)}`));
  for (let i = 0; i < lots.length; i += 1) {
    if (taken.has(i)) continue;
    const u = rng();
    const all = houses.flatMap((h, v) => (h.share > 0 ? [{ v, share: h.share, far: near(v, i) }] : []));
    const fit = all.filter((c) => c.far >= HOUSE_NEVER_WITHIN);
    if (fit.length === 0) {
      put(all.reduce((a, b) => (b.far > a.far ? b : a)).v, i); // every type is near: the one whose twin is the farthest
      continue;
    }
    const scores = fit.map((c) => (c.share * Math.min(1, c.far / HOUSE_SELDOM_WITHIN) ** 3) / (1 + count[c.v]! / c.share));
    let left = u * scores.reduce((a, b) => a + b, 0);
    const at = scores.findIndex((score) => (left -= score) <= 0);
    put(fit[at < 0 ? fit.length - 1 : at]!.v, i);
  }
  known.set(kind, deal);
  return deal;
}
