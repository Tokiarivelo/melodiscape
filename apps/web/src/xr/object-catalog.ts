/**
 * Every authored model file (`public/models/*.glb`) sorted into categories, for the object viewer page: look at the
 * objects of the worlds one by one, away from the world itself (which is heavy to manipulate). Pure data and functions.
 * `object-catalog.test.ts` checks that the list matches the folder, so a new model is never left out.
 */
import { MODEL_VARIANTS, MODELS } from './shapes/model-catalog';

export const OBJECT_CATEGORIES = [
  'vehicles',
  'buildings',
  'plants',
  'animals',
  'people',
  'sea',
  'street',
  'props',
  'funfair',
  'sky',
] as const;
export type ObjectCategory = (typeof OBJECT_CATEGORIES)[number];

/** All model files, without the `.glb` extension. */
export const MODEL_FILES: readonly string[] = [
  'ad_billboard', 'ad_billboard_car', 'ad_billboard_travel', 'ad_column', 'ad_hologram', 'ad_led_screen',
  'bicycle', 'bicycle_basket', 'boxwood_hedge', 'brain_coral', 'bush', 'cable_cabin', 'candle_cluster', 'car', 'car_city', 'car_sedan',
  'car_suv', 'castle', 'city_artdeco', 'city_balcony_block', 'city_bank', 'city_brick_apartment', 'city_brownstone',
  'city_chrysler', 'city_church', 'city_crown_tower', 'city_curved_tower', 'city_garage', 'city_glass_slab',
  'city_glass_tower', 'city_hotel', 'city_lit_apartment', 'city_loft', 'city_mall', 'city_oval_block', 'city_prism_tower',
  'city_retail_row', 'city_round_tower', 'city_shop', 'city_skyscraper', 'city_stepped_tower', 'city_tenement',
  'city_townhouse_row', 'cloud', 'clownfish', 'conifer', 'conifer_pine', 'coral_fan', 'crab', 'crystal_cluster', 'dolphin',
  'dragon', 'elephant', 'savanna_elephant', 'fair_big_top', 'fair_carousel', 'fair_coaster', 'fair_coaster_car', 'fair_paving', 'fair_drop_seats', 'fair_drop_tower',
  'fair_ferris_frame', 'fair_ferris_gondola', 'fair_ferris_wheel', 'fair_gate', 'fish_school', 'flower_planter',
  'giant_mushroom', 'giant_mushroom_parasol', 'giraffe', 'glow_flower', 'gothic_tombstone', 'halloween_ghost', 'halloween_monster', 'haunted_manor',
  'iron_gate', 'jack_o_lantern', 'jellyfish', 'kelp', 'lion', 'magic_tree', 'magic_tree_rose', 'manta_ray', 'market_stall', 'metro_car',
  'metro_head', 'mushroom_house', 'octopus', 'park_bench', 'picket_fence', 'pufferfish', 'rail_fence', 'ride_balloon', 'ride_boat', 'ride_cable', 'ride_car', 'ride_heli', 'ride_plane', 'ride_propeller', 'ride_train', 'ride_wheel',
  'road_sign', 'road_sign_no_entry', 'road_sign_parking', 'sea_anemone', 'seagrass', 'seahorse', 'seashell', 'sea_turtle',
  'sea_urchin', 'shark', 'shipwreck', 'spooky_tree', 'staghorn_coral', 'starfish', 'statue_of_liberty', 'stone_fountain',
  'stone_wall', 'street_sign', 'street_sign_bus', 'street_sign_crossing', 'tour_bathy', 'tour_diver', 'tour_galleon', 'tour_propeller', 'tour_saucer', 'tour_screw', 'tour_sub',
  'tour_zeppelin', 'tree', 'tree_birch', 'tree_linden', 'tree_oak', 'tree_poplar', 'tree_willow', 'tube_sponge',
  'village_chapel', 'village_cottage', 'village_gate', 'village_tavern', 'village_well', 'village_windmill', 'whale',
  'witch_cauldron', 'wizard_tower', 'zebra', 'zoo_gate', 'anchor', 'bubble_column', 'reef_pinnacle', 'reef_rock', 'treasure_chest', 'arch_atrium', 'arch_blades', 'arch_brick_lofts',
  'arch_copper_block', 'arch_garden_tower', 'arch_glass_corner', 'arch_helix', 'arch_petal', 'arch_rowhouse', 'arch_sail',
  'arch_timber_block', 'arch_twist', 'villa_concrete', 'villa_pavilion', 'villa_stone', 'villa_sunset', 'villa_terraces',
  'airship', 'airship_blimp', 'airship_cargo', 'airship_giant', 'balloon_hot', 'boat_cargo', 'boat_ferry', 'boat_fishing', 'boat_sail', 'boat_speed', 'boat_tug',
  'bus_city', 'bus_double', 'cab_taxi', 'car_police', 'civic_fire', 'civic_hospital', 'civic_museum', 'civic_police',
  'civic_school', 'civic_stadium', 'civic_station', 'civic_townhall', 'fire_engine', 'heli_city', 'heli_rotor',
  'home_anime', 'home_bungalow', 'home_canal', 'home_courtyard', 'home_danchi', 'home_family', 'home_loggias',
  'home_machiya', 'home_mansion', 'home_paris', 'home_timber', 'home_villa_white', 'lorry_box', 'plane_airliner',
  'plane_biplane', 'plane_cargo', 'plane_glider', 'plane_jet', 'plane_light', 'plane_propliner', 'plane_sea', 'sea_buoy', 'sea_lighthouse', 'sea_pontoon', 'shop_books', 'shop_burger', 'shop_cars',
  'shop_cinema', 'shop_halls', 'shop_konbini', 'shop_market', 'shop_petrol', 'street_lamp', 'street_mast',
  'traffic_signal', 'van_ambulance', 'van_delivery', 'village_cottage_oak', 'village_cottage_stone',
  'village_cottage_thatch', 'works_factory', 'works_greenhouse', 'works_warehouse', 'beach_bar', 'beach_boards',
  'beach_huts', 'beach_net', 'beach_set', 'beach_set_blue', 'beach_set_sun', 'beach_towels', 'beach_tower',
  'crew_chart', 'crew_flyer', 'crew_helm', 'crew_helm_b', 'crew_light', 'crew_log', 'crew_soarer', 'crew_stick', 'crew_yoke', 'crew_yoke_b', 'guest_child', 'guest_dreamer', 'guest_elder', 'guest_reader', 'guest_window',
  'palm_coconut', 'palm_royal', 'palm_young', 'sea_boulder', 'sea_rock', 'haunted_chapel', 'haunted_cottage', 'haunted_gothic',
  'haunted_greenhouse', 'haunted_inn', 'haunted_stockhouse', 'haunted_terrace', 'haunted_townhouse', 'haunted_watchtower',
];

/** First matching rule wins. */
const RULES: readonly (readonly [RegExp, ObjectCategory])[] = [
  [/^(crew|guest)_/, 'people'],
  [/^(car(_.*)?|bicycle(_.*)?|airplane|metro_.*|cable_cabin|ride_.*|tour_.*|cab_.*|van_.*|bus_.*|lorry_.*|fire_engine|boat_.*|plane_.*|heli_.*|balloon_hot|airship(_.*)?)$/, 'vehicles'],
  [/^(sea_lighthouse|sea_buoy|sea_pontoon|sea_rock|sea_boulder|beach_.*)$/, 'sea'],
  [/^fair_/, 'funfair'],
  [/^(ad_.*|road_sign.*|street_sign.*)$/, 'street'],
  [/^((city|arch|villa|shop|civic|home|works)_.*|castle|haunted_.*|mushroom_house|wizard_tower|village_(chapel|cottage.*|gate|tavern|windmill)|statue_of_liberty|zoo_gate)$/, 'buildings'],
  [/^(tree.*|palm_.*|conifer.*|bush|boxwood_hedge|spooky_tree|magic_tree.*|giant_mushroom.*|glow_flower|flower_planter)$/, 'plants'],
  [/^(brain_coral|coral_fan|staghorn_coral|tube_sponge|sea_anemone|seashell|shipwreck|kelp|seagrass|anchor|bubble_column|reef_pinnacle|reef_rock|treasure_chest)$/, 'sea'],
  [/^((savanna_)?elephant|giraffe|lion|zebra|dragon|dolphin|whale|shark|clownfish|crab|fish_school|jellyfish|manta_ray|octopus|pufferfish|seahorse|sea_turtle|starfish|sea_urchin|halloween_ghost|halloween_monster)$/, 'animals'],
  [/^cloud$/, 'sky'],
];

export function categoryOf(file: string): ObjectCategory {
  for (const [re, category] of RULES) if (re.test(file)) return category;
  return 'props';
}

/** The world kind a file is drawn as (its material and its colours come from the kind): `car` for every car body. */
export function kindOfFile(file: string): string {
  for (const [kind, variants] of Object.entries(MODEL_VARIANTS)) if (variants.includes(file)) return kind;
  for (const [kind, spec] of Object.entries(MODELS)) if (spec.file === file) return kind;
  if (/^(city|arch|villa|shop|civic|home|works)_/.test(file)) return 'building';
  return `recipe:${file}`;
}

/** Files of each category, in catalogue order; `only` (files) keeps those present in a world. Pure. */
export function modelsByCategory(only?: ReadonlySet<string>): { category: ObjectCategory; files: string[] }[] {
  return OBJECT_CATEGORIES.map((category) => ({
    category,
    files: MODEL_FILES.filter((f) => categoryOf(f) === category && (!only || only.has(f))),
  })).filter((g) => g.files.length > 0);
}

/** A file name as shown: underscores as spaces (`car_sedan` → `car sedan`). */
export function fileLabel(file: string): string {
  return file.replace(/_/g, ' ');
}
