/**
 * Authored models (I21, rebuilt in Blender in I24 by `scripts/blender/build_models.py`): GLB files in `public/models`
 * (see its LICENSE.md) that replace the procedural shapes of
 * `object-shapes.ts` / the director's recipes in templates whose `fx.material` is `polished`. Each file is one mesh with
 * its colors baked into vertex colors, so a kind keeps one geometry, one material and one InstancedMesh. The procedural
 * shape is drawn until the file has loaded, and stays if it cannot load. The LLM never sees these files: it only picks
 * kind names (data).
 */
import { SHORE_FILES } from '@/engine/beach';
import { Box3, BufferGeometry, Matrix4, Vector3 } from 'three';
import { bakedOf, lightened, withBakedLists } from './baked-lods';
import { lodLists } from './lod-twins';
import { BUILDING_TYPES } from '@/engine/building-types';
import { TOWN_HOUSES, houseScale } from '@/engine/town';
import { LOD_MATTER_TRIANGLES, LOD_MAX_TRIANGLES, LOD_STAND_IN_TRIANGLES, lightenStandIn, simplifyGeometry, type ModelDetail } from './lod';
import { LOD_ATTRIBUTE, hasMatter } from './matter-shading';
import { forgetModelParts, loadModelParts, mergedGeometry } from './model-parts';

export interface ModelSpec {
  /** File name in `/models` without extension. */
  readonly file: string;
  /** Axis the model's length runs along: the model is turned so it runs along +x (a car drives toward +x). */
  readonly forward: 'x' | 'z';
  /** Turn the model around (its nose points to the negative side of `forward`). */
  readonly flip?: boolean;
  /** Painted in the colours of the real thing (ocean life): the palette only tints it slightly instead of recolouring it. */
  readonly natural?: boolean;
  /** The file whose named parts the object editor opens, when the one drawn in the world has none (`build_zoo.py`, `build_village.py`). */
  readonly parts?: string;
  /** Scale on top of the footprint (a castle must tower over the village though recipes stop at a 1.5 footprint). */
  readonly scale?: number;
  /** For the levels of detail, count the model as at least this many metres long: a creature shown far larger than life would stay at its finest from any distance. */
  readonly lodSide?: number;
}

/** Life of the sea (`build_sea.py`, `build_reef.py`): `scale` holds the order of sizes, whale over shark over turtle over clownfish. */
const sea = (file: string, scale = 1): ModelSpec => ({ file, forward: 'x', natural: true, scale, lodSide: 14 });

/** Kind (`tree`, `recipe:shark`…) to model. Kinds not listed keep their procedural shape. */
export const MODELS: Readonly<Record<string, ModelSpec>> = {
  // Real tree species (`scripts/blender/build_trees.py`), painted in their own colours. `scale` is the crown width relative to
  // the London plane (`tree`), so an oak is broad, a birch slim and a poplar a narrow column at the same footprint.
  tree: { file: 'tree', forward: 'x', natural: true },
  tree_oak: { file: 'tree_oak', forward: 'x', natural: true, scale: 1.58 },
  tree_linden: { file: 'tree_linden', forward: 'x', natural: true, scale: 0.85 },
  tree_birch: { file: 'tree_birch', forward: 'x', natural: true, scale: 0.6 },
  tree_poplar: { file: 'tree_poplar', forward: 'x', natural: true, scale: 0.46 },
  tree_willow: { file: 'tree_willow', forward: 'x', natural: true, scale: 1.06 },
  conifer: { file: 'conifer', forward: 'x', natural: true },
  conifer_pine: { file: 'conifer_pine', forward: 'x', natural: true, scale: 1.1 },
  bush: { file: 'bush', forward: 'x' },
  cloud: { file: 'cloud', forward: 'x' },
  car: { file: 'car', forward: 'x' },
  car_sedan: { file: 'car_sedan', forward: 'x' },
  car_suv: { file: 'car_suv', forward: 'x' },
  car_city: { file: 'car_city', forward: 'x' },
  bicycle: { file: 'bicycle', forward: 'x' }, // somebody on it (`build_cycles.py`); the frame takes the colour
  bicycle_basket: { file: 'bicycle_basket', forward: 'x' },
  airplane: { file: 'plane_airliner', forward: 'x', natural: true }, // `build_aircraft.py`, in the paint of its invented airline
  // Ocean life (`scripts/blender/build_sea.py`, `build_reef.py`): used by polished templates that define a recipe of that name.
  'recipe:whale': sea('whale', 2.1),
  'recipe:shark': sea('shark', 1.25),
  'recipe:dolphin': sea('dolphin', 0.95),
  'recipe:manta_ray': sea('manta_ray', 0.9),
  'recipe:sea_turtle': sea('sea_turtle', 0.6),
  'recipe:jellyfish': sea('jellyfish', 0.85),
  'recipe:octopus': sea('octopus', 0.8),
  'recipe:seahorse': sea('seahorse', 0.8),
  'recipe:clownfish': sea('clownfish', 0.5),
  'recipe:fish_school': sea('fish_school', 1.2),
  'recipe:pufferfish': sea('pufferfish', 0.65),
  'recipe:kelp': sea('kelp', 1.7),
  'recipe:seagrass': sea('seagrass', 1.1),
  'recipe:staghorn_coral': sea('staghorn_coral', 1.15),
  'recipe:brain_coral': sea('brain_coral', 0.95),
  'recipe:coral_fan': sea('coral_fan', 0.95),
  'recipe:tube_sponge': sea('tube_sponge'),
  'recipe:sea_anemone': sea('sea_anemone', 0.8),
  'recipe:starfish': sea('starfish', 0.5),
  'recipe:sea_urchin': sea('sea_urchin', 0.95),
  'recipe:crab': sea('crab', 0.55),
  'recipe:seashell': sea('seashell', 0.5),
  'recipe:shipwreck': sea('shipwreck', 2.7),
  'recipe:bubble_column': sea('bubble_column', 0.9),
  'recipe:anchor': sea('anchor', 0.9),
  'recipe:treasure_chest': sea('treasure_chest', 0.75),
  reef_rock: sea('reef_rock', 1.6),
  reef_pinnacle: sea('reef_pinnacle', 1.4),
  // Enchanted Realm (I40, `scripts/blender/build_fantasy.py`): used by polished templates that define a recipe of that name.
  'recipe:castle': { file: 'castle', forward: 'x', natural: true, scale: 1.8 },
  // New York Skyline (`scripts/blender/build_city.py`): the monument of the park.
  'recipe:statue_of_liberty': { file: 'statue_of_liberty', forward: 'x', natural: true, scale: 1.26 },
  'recipe:wizard_tower': { file: 'wizard_tower', forward: 'x', natural: true },
  'recipe:mushroom_house': { file: 'mushroom_house', forward: 'x', natural: true, scale: 0.63 },
  'recipe:giant_mushroom': { file: 'giant_mushroom', forward: 'x', natural: true },
  giant_mushroom_parasol: { file: 'giant_mushroom_parasol', forward: 'x', natural: true },
  'recipe:crystal_cluster': { file: 'crystal_cluster', forward: 'x', natural: true },
  'recipe:magic_tree': { file: 'magic_tree', forward: 'x', natural: true },
  magic_tree_rose: { file: 'magic_tree_rose', forward: 'x', natural: true },
  'recipe:dragon': { file: 'dragon', forward: 'x', natural: true, scale: 1.5 },
  'recipe:glow_flower': { file: 'glow_flower', forward: 'x', natural: true },
  // Realistic village (`scripts/blender/build_village.py`): used by polished village templates.
  'recipe:village_cottage': { file: 'village_cottage_oak', parts: 'village_cottage', forward: 'x', natural: true, scale: 0.79 },
  village_cottage_thatch: { file: 'village_cottage_thatch', forward: 'x', natural: true, scale: 0.71 },
  village_cottage_stone: { file: 'village_cottage_stone', forward: 'x', natural: true, scale: 0.64 },
  'recipe:village_tavern': { file: 'village_tavern', forward: 'x', natural: true, scale: 0.92 },
  'recipe:village_chapel': { file: 'village_chapel', forward: 'x', natural: true, scale: 1.25 },
  'recipe:village_windmill': { file: 'village_windmill', forward: 'x', natural: true, scale: 1.25 },
  'recipe:village_well': { file: 'village_well', forward: 'x', natural: true, scale: 0.273 },
  // Zoo (`scripts/blender/build_savanna.py`): the zoo block of a town. The older elephant keeps its named parts for the object editor.
  'recipe:zoo_gate': { file: 'zoo_gate', forward: 'x', natural: true },
  'recipe:elephant': { file: 'savanna_elephant', forward: 'x', natural: true, parts: 'elephant' },
  'recipe:giraffe': { file: 'giraffe', forward: 'x', natural: true },
  'recipe:zebra': { file: 'zebra', forward: 'x', natural: true },
  'recipe:lion': { file: 'lion', forward: 'x', natural: true },
  // Funfair (`scripts/blender/build_rides.py`): the amusement park block of a city with an urban norm.
  'recipe:fair_gate': { file: 'fair_gate', forward: 'x', natural: true },
  'recipe:fair_ferris_frame': { file: 'fair_ferris_frame', forward: 'x', natural: true },
  'recipe:fair_ferris_wheel': { file: 'fair_ferris_wheel', forward: 'x', natural: true },
  'recipe:fair_ferris_gondola': { file: 'fair_ferris_gondola', forward: 'x', natural: true },
  'recipe:fair_carousel': { file: 'fair_carousel', forward: 'x', natural: true },
  'recipe:fair_coaster': { file: 'fair_coaster', forward: 'x', natural: true },
  'recipe:fair_coaster_car': { file: 'fair_coaster_car', forward: 'x', natural: true },
  'recipe:fair_paving': { file: 'fair_paving', forward: 'x', natural: true },
  'recipe:fair_drop_tower': { file: 'fair_drop_tower', forward: 'x', natural: true },
  'recipe:fair_drop_seats': { file: 'fair_drop_seats', forward: 'x', natural: true },
  'recipe:fair_big_top': { file: 'fair_big_top', forward: 'x', natural: true },
  // Transit (`scripts/blender/build_transit.py`): the metro cars and the cable car cabin of a town or city.
  'recipe:metro_head': { file: 'metro_head', forward: 'x', natural: true },
  'recipe:metro_car': { file: 'metro_car', forward: 'x', natural: true },
  'recipe:cable_cabin': { file: 'cable_cabin', forward: 'x', natural: true },
  // Town props (`scripts/blender/build_street.py`): street and garden furniture of every polished town.
  'recipe:park_bench': { file: 'park_bench', forward: 'x', natural: true, scale: 0.22 },
  'recipe:stone_fountain': { file: 'stone_fountain', forward: 'x', natural: true, scale: 0.27 },
  'recipe:market_stall': { file: 'market_stall', forward: 'x', natural: true, scale: 0.28 },
  'recipe:picket_fence': { file: 'picket_fence', forward: 'x', natural: true },
  'recipe:village_gate': { file: 'village_gate', forward: 'x', natural: true },
  'recipe:rail_fence': { file: 'rail_fence', forward: 'x', natural: true },
  'recipe:stone_wall': { file: 'stone_wall', forward: 'x', natural: true },
  'recipe:boxwood_hedge': { file: 'boxwood_hedge', forward: 'x', natural: true },
  'recipe:flower_planter': { file: 'flower_planter', forward: 'x', natural: true, scale: 0.225 },
  // City adverts (`scripts/blender/build_adverts.py`): their films and holograms are drawn by the matters `advert` and `holo` (`matter-glsl.ts`).
  'recipe:led_screen': { file: 'ad_led_screen', forward: 'x', natural: true },
  'recipe:hologram': { file: 'ad_hologram', forward: 'x', natural: true, scale: 0.45 },
  'recipe:ad_column': { file: 'ad_column', forward: 'x', natural: true, scale: 0.68 },
  // Street furniture of the cities (`build_street.py`, `build_adverts.py`): printed billboards, road signs, street signs, each with variants
  // (`MODEL_VARIANTS`), scaled to their real size against the cars (a 60 cm sign, a 12 m billboard).
  'recipe:billboard': { file: 'ad_billboard', forward: 'x', natural: true },
  'recipe:road_sign': { file: 'road_sign', forward: 'x', natural: true, scale: 0.082 },
  'recipe:street_sign': { file: 'street_sign', forward: 'x', natural: true, scale: 0.089 },
  ad_billboard_travel: { file: 'ad_billboard_travel', forward: 'x', natural: true },
  ad_billboard_car: { file: 'ad_billboard_car', forward: 'x', natural: true },
  road_sign_no_entry: { file: 'road_sign_no_entry', forward: 'x', natural: true, scale: 0.082 },
  road_sign_parking: { file: 'road_sign_parking', forward: 'x', natural: true, scale: 0.068 },
  street_sign_bus: { file: 'street_sign_bus', forward: 'x', natural: true, scale: 0.069 },
  street_sign_crossing: { file: 'street_sign_crossing', forward: 'x', natural: true, scale: 0.068 },
  // Street lamps and signals (`build_street.py`): placed by the town itself (`views/street-lamps.ts`, `views/city-view.ts`).
  street_lamp: { file: 'street_lamp', forward: 'x', natural: true },
  street_mast: { file: 'street_mast', forward: 'x', natural: true },
  traffic_signal: { file: 'traffic_signal', forward: 'x', natural: true },
  // Halloween (`scripts/blender/build_halloween.py`): used by polished Halloween templates.
  'recipe:jack_o_lantern': { file: 'jack_o_lantern', forward: 'x', natural: true, scale: 0.46 },
  // The manor and the other houses of its town (`TOWN_HOUSES`, `scripts/blender/build_hollow.py`), each at its real size on a lot.
  ...Object.fromEntries(
    Object.entries(TOWN_HOUSES).flatMap(([kind, houses]) => houses.map((h, i): [string, ModelSpec] => [i === 0 ? kind : h.file, { file: h.file, forward: 'x', natural: true, scale: houseScale(h) }])),
  ),
  'recipe:halloween_ghost': { file: 'halloween_ghost', forward: 'x', natural: true, scale: 0.34 },
  'recipe:halloween_monster': { file: 'halloween_monster', forward: 'x', natural: true, scale: 0.36 },
  'recipe:spooky_tree': { file: 'spooky_tree', forward: 'x', natural: true },
  'recipe:gothic_tombstone': { file: 'gothic_tombstone', forward: 'x', natural: true, scale: 0.6 },
  'recipe:witch_cauldron': { file: 'witch_cauldron', forward: 'x', natural: true, scale: 0.36 },
  'recipe:candle_cluster': { file: 'candle_cluster', forward: 'x', natural: true, scale: 0.45 },
  'recipe:iron_gate': { file: 'iron_gate', forward: 'x', natural: true, scale: 0.7 },
  // Forged objects (spec 18 task 11.1, `forge-models.ts`): kept from the Music Forge and placed in a world as landmarks;
  // made from their procedural build or their figurine GLB, not from a file of `/models`.
  'recipe:forge_iron_warden': { file: 'forge_iron_warden', forward: 'x', natural: true },
  'recipe:forge_lyra_strand': { file: 'forge_lyra_strand', forward: 'x', natural: true },
  'recipe:forge_bassbreaker': { file: 'forge_bassbreaker', forward: 'x', natural: true },
  'recipe:forge_echo_fox': { file: 'forge_echo_fox', forward: 'x', natural: true },
  'recipe:forge_hollow_regent': { file: 'forge_hollow_regent', forward: 'x', natural: true },
  'recipe:forge_cottage': { file: 'forge_cottage', forward: 'x', natural: true },
  'recipe:forge_lighthouse': { file: 'forge_lighthouse', forward: 'x', natural: true },
  'recipe:forge_townhouse': { file: 'forge_townhouse', forward: 'x', natural: true },
  'recipe:forge_music_box': { file: 'forge_music_box', forward: 'x', natural: true },
};

/**
 * What moves by itself round a town (`engine/fleet.ts`): service vehicles, boats, moorings, aircraft, at their real size, and round the other worlds. Kept apart from
 * `MODELS`, which is fetched ahead for every world and offered in the template editor: these load with the world that shows them.
 */
export const FLEET_FILES = [
  'cab_taxi', 'car_police', 'van_delivery', 'van_ambulance', 'bus_city', 'bus_double', 'lorry_box', 'fire_engine',
  'boat_sail', 'boat_fishing', 'boat_ferry', 'boat_tug', 'boat_cargo', 'boat_speed', 'sea_lighthouse', 'sea_buoy', 'sea_pontoon',
  'plane_airliner', 'plane_light', 'plane_sea', 'heli_city', 'heli_rotor', 'balloon_hot', 'airship',
  'plane_biplane', 'plane_glider', 'plane_jet', 'plane_cargo', 'airship_giant', 'airship_blimp', 'airship_cargo', 'plane_propliner',
  'crew_yoke', 'crew_yoke_b', 'crew_helm', 'crew_helm_b', 'crew_flyer', 'crew_soarer', 'crew_stick', 'crew_light', 'crew_chart', 'crew_log', // the people aboard (`engine/cabin-life.ts`)
  'guest_reader', 'guest_window', 'guest_elder', 'guest_dreamer', 'guest_child',
  'tour_sub', 'tour_bathy', 'tour_zeppelin', 'tour_saucer', 'tour_diver', 'tour_galleon', 'tour_screw', 'tour_propeller', // the line of a world without a town (`engine/tour.ts`)
] as const;

/** The model of a kind of the catalogue, or a file of the fleet or of the beach. */
export const specOf = (kind: string): ModelSpec | undefined =>
  MODELS[kind] ?? ((FLEET_FILES as readonly string[]).includes(kind) || (SHORE_FILES as readonly string[]).includes(kind) ? { file: kind, forward: 'x', natural: true } : undefined);

/**
 * Body variants of a kind: instance slot `s` wears the model `[kind, ...variants][s % (1 + variants.length)]`, each variant
 * being its own InstancedMesh (one more draw call per variant, same material). Cars: hatchback (Golf), saloon (Corolla), SUV (RAV4), city car (Fiat 500), from `build_cars.py`.
 */
export const MODEL_VARIANTS: Readonly<Record<string, readonly string[]>> = {
  car: ['car_sedan', 'car_suv', 'car_city'],
  bicycle: ['bicycle_basket'],
  tree: ['tree_oak', 'tree_linden', 'tree_birch', 'tree_poplar', 'tree_willow'],
  conifer: ['conifer_pine'],
  'recipe:giant_mushroom': ['giant_mushroom_parasol'],
  'recipe:magic_tree': ['magic_tree_rose'],
  'recipe:village_cottage': ['village_cottage_thatch', 'village_cottage_stone'],
  ...Object.fromEntries(Object.entries(TOWN_HOUSES).map(([kind, houses]) => [kind, houses.slice(1).map((h) => h.file)])), // a town deals them lot by lot (`dealHouses`), not in turn
  'recipe:billboard': ['ad_billboard_travel', 'ad_billboard_car'],
  'recipe:road_sign': ['road_sign_no_entry', 'road_sign_parking'],
  'recipe:street_sign': ['street_sign_bus', 'street_sign_crossing'],
};

export function variantOf(kind: string, slot: number): number {
  const n = 1 + (MODEL_VARIANTS[kind]?.length ?? 0);
  return n === 1 ? 0 : ((slot % n) + n) % n;
}

/** Models painted in natural colours (see `ModelSpec.natural`). */
export function isNaturalModel(kind: string): boolean {
  return MODELS[kind]?.natural === true;
}

/** Under water the plain shapes of the notes (hills, crystals, towers) are rocks of the reef. */
const REEF_STAND_INS: Readonly<Record<string, string>> = { terrain_ridge: 'reef_rock', crystal: 'reef_rock', cluster: 'reef_rock', spike: 'reef_pinnacle', building: 'reef_pinnacle' };

/** The catalogue entry that draws `kind` in a world: its own, or the reef rock that stands for it under water. */
export function modelKindOf(kind: string, underwater: boolean): string {
  return (underwater && REEF_STAND_INS[kind]) || kind;
}

export function hasModel(kind: string): boolean {
  return kind in MODELS;
}

/**
 * Fits a model in the instance frame: base at y = 0, centred on x / z, length along +x, uniform scale so its longest
 * horizontal side is 1 (the instance scale then gives `footprint` metres) and its height keeps the model's own
 * proportions given the instance height `nominalHeight` (`footprint / nominalHeight` compensates the non-uniform scale).
 */
export function fitModel(
  geometry: BufferGeometry,
  spec: Pick<ModelSpec, 'forward' | 'flip' | 'scale'>,
  footprint: number,
  nominalHeight: number,
): BufferGeometry {
  const g = movable(geometry).applyMatrix4(fitMatrix(geometry, spec, footprint, nominalHeight));
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return g;
}

const corner = new Vector3();

/** A copy whose places and normals may be moved; all that a move leaves as it is belongs to both. */
function movable(geometry: BufferGeometry): BufferGeometry {
  const g = new BufferGeometry();
  for (const [name, a] of Object.entries(geometry.attributes)) g.setAttribute(name, name === 'position' || name === 'normal' ? a.clone() : a);
  if (geometry.index) g.setIndex(geometry.index);
  for (const { start, count, materialIndex } of geometry.groups) g.addGroup(start, count, materialIndex);
  g.userData = geometry.userData;
  return g;
}

/** The transform `fitModel` applies to `geometry`, so a point of the model (an anchor) can follow it. */
export function fitMatrix(
  geometry: BufferGeometry,
  spec: Pick<ModelSpec, 'forward' | 'flip' | 'scale'>,
  footprint: number,
  nominalHeight: number,
): Matrix4 {
  const turn = new Matrix4();
  if (spec.forward === 'z') turn.premultiply(new Matrix4().makeRotationY(Math.PI / 2));
  if (spec.flip) turn.premultiply(new Matrix4().makeRotationY(Math.PI));
  const box = new Box3();
  const at = geometry.getAttribute('position');
  for (let i = 0; i < at.count; i += 1) box.expandByPoint(corner.fromBufferAttribute(at, i).applyMatrix4(turn));
  const side = Math.max(box.max.x - box.min.x, box.max.z - box.min.z);
  const k = spec.scale ?? 1;
  return new Matrix4()
    .makeScale(k / side, (k * footprint) / (side * nominalHeight), k / side)
    .multiply(new Matrix4().makeTranslation(-(box.max.x + box.min.x) / 2, -box.min.y, -(box.max.z + box.min.z) / 2))
    .multiply(turn);
}

/**
 * Authored models of the city building variants (`scripts/blender/build_town.py`, `build_towers.py`), by index in `BUILDING_VARIANTS`. A
 * variant is a unit box (x, z in -0.5..0.5, y in 0..1) that the instance scale stretches to its footprint and height.
 */
export const BUILDING_VARIANT_MODELS: Readonly<Record<number, string>> = {
  0: 'city_glass_tower',
  2: 'city_brick_apartment',
  3: 'city_shop',
  4: 'city_skyscraper',
  7: 'city_artdeco',
};

/**
 * Real size of each authored building: how much of its lot it fills (width of the longest side) and its height as a multiple
 * of that width, picked by the note and the lot. Heights keep the proportions of the models, so no tower is a needle and no
 * house is a box; the lot itself follows the urban norm of the template (`URBAN_BLOCK_PITCH`: 28 m lots in New York).
 */
export const AUTHORED_BUILDING_SIZE: Readonly<Record<string, { readonly fill: number; readonly minAspect: number; readonly maxAspect: number }>> = {
  ...Object.fromEntries(BUILDING_TYPES.map((b) => [b.model, { fill: 0.95, minAspect: b.h / Math.max(b.w, b.d), maxAspect: b.h / Math.max(b.w, b.d) }])), // `engine/building-types.ts`
  city_brownstone: { fill: 0.95, minAspect: 1.176, maxAspect: 1.176 },
  city_shop: { fill: 0.87, minAspect: 0.956, maxAspect: 0.956 },
  city_brick_apartment: { fill: 0.95, minAspect: 1.871, maxAspect: 1.871 },
  city_hotel: { fill: 0.95, minAspect: 2.308, maxAspect: 2.308 },
  city_loft: { fill: 0.95, minAspect: 1.777, maxAspect: 1.777 },
  city_glass_tower: { fill: 0.77, minAspect: 6.010, maxAspect: 6.010 },
  city_skyscraper: { fill: 0.95, minAspect: 6.050, maxAspect: 6.050 },
  city_artdeco: { fill: 0.95, minAspect: 5.490, maxAspect: 5.490 },
  city_chrysler: { fill: 0.91, minAspect: 5.753, maxAspect: 5.753 },
  city_bank: { fill: 0.95, minAspect: 1.129, maxAspect: 1.129 },
  city_church: { fill: 0.95, minAspect: 1.856, maxAspect: 1.856 },
  city_glass_slab: { fill: 0.95, minAspect: 3.089, maxAspect: 3.089 },
  city_balcony_block: { fill: 0.95, minAspect: 1.674, maxAspect: 1.674 },
  city_tenement: { fill: 0.95, minAspect: 1.731, maxAspect: 1.731 },
  city_stepped_tower: { fill: 0.95, minAspect: 4.004, maxAspect: 4.004 },
  city_garage: { fill: 0.95, minAspect: 1.151, maxAspect: 1.151 },
  city_townhouse_row: { fill: 0.95, minAspect: 0.855, maxAspect: 0.855 },
  city_curved_tower: { fill: 0.95, minAspect: 4.249, maxAspect: 4.249 },
  city_round_tower: { fill: 0.72, minAspect: 5.919, maxAspect: 5.919 },
  city_oval_block: { fill: 0.95, minAspect: 1.540, maxAspect: 1.540 },
  city_lit_apartment: { fill: 0.95, minAspect: 3.069, maxAspect: 3.069 },
  city_crown_tower: { fill: 0.80, minAspect: 5.450, maxAspect: 5.450 },
  city_prism_tower: { fill: 0.86, minAspect: 6.253, maxAspect: 6.253 },
  city_mall: { fill: 0.96, minAspect: 0.221, maxAspect: 0.221 },
  city_retail_row: { fill: 0.95, minAspect: 0.624, maxAspect: 0.624 },
  // Contemporary architecture (`build_architecture.py`), at its real size on a double lot of 32 m: height / longest side of the file.
  arch_twist: { fill: 0.92, minAspect: 4.643, maxAspect: 4.643 },
  arch_garden_tower: { fill: 0.96, minAspect: 4.192, maxAspect: 4.192 },
  arch_sail: { fill: 0.96, minAspect: 3.898, maxAspect: 3.898 },
  arch_blades: { fill: 0.92, minAspect: 5.101, maxAspect: 5.101 },
  arch_petal: { fill: 0.94, minAspect: 4.484, maxAspect: 4.484 },
  arch_helix: { fill: 0.96, minAspect: 1.977, maxAspect: 1.977 },
  arch_glass_corner: { fill: 0.86, minAspect: 1.159, maxAspect: 1.159 },
  arch_copper_block: { fill: 0.78, minAspect: 1.211, maxAspect: 1.211 },
  arch_timber_block: { fill: 0.78, minAspect: 1.163, maxAspect: 1.163 },
  arch_atrium: { fill: 0.94, minAspect: 0.613, maxAspect: 0.613 },
  arch_brick_lofts: { fill: 0.78, minAspect: 0.705, maxAspect: 0.705 },
  arch_rowhouse: { fill: 0.92, minAspect: 0.305, maxAspect: 0.305 },
  villa_terraces: { fill: 0.96, minAspect: 0.399, maxAspect: 0.399 },
  villa_sunset: { fill: 0.92, minAspect: 0.446, maxAspect: 0.446 },
  villa_concrete: { fill: 0.8, minAspect: 0.303, maxAspect: 0.303 },
  villa_stone: { fill: 0.92, minAspect: 0.323, maxAspect: 0.323 },
  villa_pavilion: { fill: 0.96, minAspect: 0.284, maxAspect: 0.284 },
};

/**
 * Living City at night: a real city of many kinds of buildings, chosen by its zones (`engine/city.ts` `ZONED_CITIES`):
 * modern lit towers downtown (curved and round glass of La Défense, faceted turquoise glass, a floodlit gold crown, a glass
 * slab, a stepped tower, a hotel), stores, banks, a parking garage and shopping centres on the commercial avenues, and
 * brownstones, terraces, tenements and balcony blocks in the residential districts, so no procedural box is drawn and no
 * one model repeats everywhere.
 */
const LIVING_CITY_MODELS: Readonly<Record<number, string>> = Object.fromEntries(BUILDING_TYPES.map((t, i) => [i, t.model]));

/** Authored buildings whose facades turn round their axis: their window columns follow the angle (`MW_CURVED`). */
export const CURVED_BUILDING_MODELS: ReadonlySet<string> = new Set(['city_round_tower', 'city_oval_block', 'city_prism_tower', 'city_curved_tower']);

/** Templates whose nine building variants are all authored models: none of the procedural boxes is ever drawn. */
const FULL_BUILDING_MODELS: Readonly<Record<string, Readonly<Record<number, string>>>> = {
  'living-city': LIVING_CITY_MODELS,
  'coral-bay': LIVING_CITY_MODELS,
  'new-york-skyline': {
    ...BUILDING_VARIANT_MODELS,
    1: 'city_brownstone',
    5: 'city_hotel',
    6: 'city_loft',
    8: 'city_chrysler',
    // Variants 9 and up exist only in cities with an urban norm (`URBAN_VARIANT_TABLE` in `engine/city.ts`).
    9: 'city_bank',
    10: 'city_church',
    11: 'city_glass_slab',
    12: 'city_balcony_block',
    13: 'city_tenement',
    14: 'city_stepped_tower',
    15: 'city_garage',
    16: 'city_townhouse_row',
  },
};

/** The authored building model of each variant index for a template (Living City: 21, by zone; New York Skyline: 17). */
export function buildingModelsOf(templateId: string, planned = false): Readonly<Record<number, string>> {
  return FULL_BUILDING_MODELS[templateId] ?? (planned ? PLAN_BUILDING_MODELS : BUILDING_VARIANT_MODELS);
}

/**
 * A world on a base plan (`generators.plan`): its houses, villas and warehouses are the authored brownstone, townhouse
 * row and loft instead of boxes (the pagoda stays procedural). The same files as New York Skyline, so no new download.
 */
const PLAN_BUILDING_MODELS: Readonly<Record<number, string>> = { ...BUILDING_VARIANT_MODELS, 1: 'city_brownstone', 5: 'city_townhouse_row', 6: 'city_loft' };

/** Fits a building model in the unit box of a building variant: base at y = 0, centred, longest side 1, height 1. */
export function fitBuildingModel(geometry: BufferGeometry): BufferGeometry {
  const g = movable(geometry);
  g.computeBoundingBox();
  const box = g.boundingBox!;
  const side = Math.max(box.max.x - box.min.x, box.max.z - box.min.z);
  const height = Math.max(1e-6, box.max.y - box.min.y);
  g.translate(-(box.max.x + box.min.x) / 2, -box.min.y, -(box.max.z + box.min.z) / 2);
  g.applyMatrix4(new Matrix4().makeScale(1 / side, 1 / height, 1 / side)); // normals follow through the normal matrix
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return g;
}

const cache = new Map<string, Promise<BufferGeometry | null>>();
/** Files whose load has finished, so a view that is built again (a colour change) can use them in the same frame. */
const settled = new Map<string, BufferGeometry | null>();

/** The geometry of a file already loaded by `loadModelFile` (`null`: it could not load); `undefined` while it is not known yet. */
export function peekModelFile(file: string, detail: ModelDetail = 'full'): BufferGeometry | null | undefined {
  return settled.get(detailKey(file, detail));
}

/** The raw merged geometry of a kind's model, loaded once; `null` when there is none or it cannot load. */
export function loadModelGeometry(kind: string, base = '/models', detail: ModelDetail = 'full'): Promise<BufferGeometry | null> {
  const spec = specOf(kind);
  if (!spec) return Promise.resolve(null);
  return loadModelFile(spec.file, base, detail);
}

const detailKey = (file: string, detail: ModelDetail) => (detail === 'full' ? file : `${file}@${detail}`);

/**
 * The raw merged geometry of a GLB file in `/models`, loaded once; `null` when it cannot load. `detail` other than
 * `full` gives a lighter copy (`lod.ts`), made once per file and detail; the editor always asks for `full`.
 */
export function loadModelFile(file: string, base = '/models', detail: ModelDetail = 'full', priority = 0): Promise<BufferGeometry | null> {
  const key = detailKey(file, detail);
  let promise = cache.get(key);
  if (!promise) {
    const source =
      detail === 'full'
        ? loadModelParts(file, base, priority)
            .then((model) => {
              const merged = model && mergedGeometry(model);
              forgetModelParts(file, base);
              return merged && hasMatter(merged) && base === '/models' ? withBakedLists(merged, `${base}/${file}.lod`) : merged;
            })
            .catch(() => null)
        : // A model with levels keeps its detailed parts (its twins draw them up close only), but not a heavy stand-in; one with lists made beforehand has its light levels already.
          loadModelFile(file, base, 'full', priority).then((full) => {
            if (!full) return full;
            if (bakedOf(full)) {
              const light = lightened(full, lodLists(full), LOD_ATTRIBUTE);
              if (light !== full) for (const kept of [cache, settled]) kept.delete(file); // whoever wants the whole model (a cabin) has it read again
              return light;
            }
            if (full.hasAttribute(LOD_ATTRIBUTE)) return lightenStandIn(full, LOD_ATTRIBUTE, LOD_STAND_IN_TRIANGLES);
            return simplifyGeometry(full, hasMatter(full) ? LOD_MATTER_TRIANGLES : LOD_MAX_TRIANGLES[detail]);
          });
    promise = source.then((geometry) => {
      settled.set(key, geometry);
      return geometry;
    });
    cache.set(key, promise);
  }
  return promise;
}
