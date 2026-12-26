/**
 * The buildings a planned city may hold, at their real size: one line for each model of `public/models`. The index in the list is the
 * building variant (`Lot.variant`), so lines are only ever added at the end. `city-plan.ts` deals them over the quarters; `model-catalog.ts`
 * reads the files and the proportions here. Sizes in metres (`node scripts/blender/tools/dims.cjs FILE`): `w` along the street, `d` deep, `h` high.
 */

/** The quarters of a planned city. */
export type CityZone = 'downtown' | 'commercial' | 'residential' | 'oldtown' | 'terrace' | 'suburb' | 'garden' | 'works';

export interface BuildingType {
  readonly model: string;
  readonly w: number;
  readonly d: number;
  readonly h: number;
  /** How gladly each quarter takes it (0 or absent: never). */
  readonly in: Partial<Record<CityZone, number>>;
  /** Most of them in one city; a school, a museum or a stadium is there once. */
  readonly max?: number;
  /** Placed first, in the best block of its quarters, so that every city has one. */
  readonly civic?: true;
  /** Needs a block for itself (its car park, its square). */
  readonly estate?: true;
}

const T = (model: string, w: number, d: number, h: number, zones: BuildingType['in'], more: Partial<BuildingType> = {}): BuildingType => ({ model, w, d, h, in: zones, ...more });

export const BUILDING_TYPES: readonly BuildingType[] = [
  T('city_curved_tower', 31.31, 19.75, 133.05, { downtown: 1 }, { max: 2 }),
  T('city_brownstone', 15.31, 14.1, 18, { terrace: 3, oldtown: 0.4 }),
  T('city_lit_apartment', 15.2, 15.1, 46.64, { residential: 2, commercial: 0.7 }),
  T('city_shop', 13.9, 13.3, 13.29, { commercial: 2, terrace: 0.6, oldtown: 0.6 }),
  T('city_prism_tower', 26.4, 27.4, 171.35, { downtown: 1 }, { max: 2 }),
  T('city_townhouse_row', 16.15, 12.07, 13.81, { terrace: 3, residential: 0.4 }),
  T('city_oval_block', 33.15, 25.3, 51.06, { downtown: 0.8, commercial: 0.6 }, { max: 3 }),
  T('city_round_tower', 23.2, 23.2, 137.3, { downtown: 1 }, { max: 2 }),
  T('city_crown_tower', 24.79, 25.6, 139.5, { downtown: 1 }, { max: 2 }),
  T('city_bank', 15.6, 18.6, 21, { downtown: 0.8, commercial: 1 }, { max: 4 }),
  T('city_church', 14.75, 18.36, 34.08, { oldtown: 1, terrace: 0.6, suburb: 0.5 }, { max: 3, civic: true }),
  T('city_glass_slab', 32, 22.77, 98.84, { downtown: 1, commercial: 0.3 }, { max: 3 }),
  T('city_balcony_block', 15.91, 18.29, 30.62, { residential: 2 }),
  T('city_tenement', 14.1, 15.31, 26.49, { residential: 1, terrace: 0.8, commercial: 0.5 }),
  T('city_stepped_tower', 34.55, 20.57, 138.35, { downtown: 1 }, { max: 2 }),
  T('city_garage', 16.08, 14.9, 18.5, { commercial: 0.6, downtown: 0.3 }, { max: 3 }),
  T('city_hotel', 16.22, 16.2, 37.44, { commercial: 1.2, downtown: 0.8 }),
  T('city_retail_row', 15.86, 11.63, 9.89, { commercial: 2, residential: 0.4 }),
  T('city_mall', 65, 54.3, 14.39, { commercial: 1 }, { max: 2, civic: true, estate: true }),
  T('city_brick_apartment', 14.95, 15.95, 29.84, { residential: 1.5, terrace: 0.6, commercial: 0.6 }),
  T('city_loft', 15.5, 15.06, 27.54, { works: 1.4, commercial: 1, residential: 0.6 }),
  T('arch_twist', 29.39, 29.39, 136.5, { downtown: 1 }, { max: 2 }),
  T('arch_garden_tower', 33.39, 33.39, 140, { downtown: 1, residential: 0.3 }, { max: 2 }),
  T('arch_sail', 28.32, 37.47, 146, { downtown: 1 }, { max: 2 }),
  T('arch_blades', 34.6, 28.38, 176.5, { downtown: 1 }, { max: 2 }),
  T('arch_petal', 34.12, 30.05, 153, { downtown: 1 }, { max: 2 }),
  T('arch_helix', 32.5, 28.91, 64.24, { downtown: 0.6, commercial: 0.6 }, { max: 2 }),
  T('arch_glass_corner', 26.8, 25.27, 31.05, { commercial: 1.2, downtown: 0.4 }),
  T('arch_copper_block', 22, 19.24, 26.65, { commercial: 0.9, residential: 1.2 }),
  T('arch_timber_block', 22.2, 21.5, 25.81, { residential: 1.6, commercial: 0.5 }),
  T('arch_atrium', 30.05, 18.3, 18.42, { commercial: 0.8, works: 0.4 }, { max: 3 }),
  T('arch_brick_lofts', 21.78, 14.4, 15.36, { works: 1, residential: 1, commercial: 0.7 }),
  T('arch_rowhouse', 27.15, 17.6, 8.28, { suburb: 1, residential: 0.6, terrace: 0.6 }),
  T('villa_terraces', 29.97, 19.53, 11.97, { suburb: 1.6 }),
  T('villa_sunset', 26.61, 22.84, 11.87, { suburb: 1.6 }),
  T('villa_concrete', 21.06, 18.82, 6.38, { suburb: 1.6, garden: 0.3 }),
  T('villa_stone', 27.36, 15.92, 8.85, { suburb: 1.6 }),
  T('villa_pavilion', 31.19, 15.71, 8.85, { suburb: 1.4 }),
  T('city_artdeco', 30.1, 31.25, 171.6, { downtown: 1 }, { max: 2 }),
  T('city_glass_tower', 22.71, 24.51, 147.3, { downtown: 1 }, { max: 2 }),
  T('city_skyscraper', 32.4, 22.4, 196, { downtown: 1 }, { max: 2 }),
  // Shops, the town's own buildings, homes of many countries and works (`build_shops.py`, `build_civic.py`, `build_homes.py`).
  T('shop_burger', 30.82, 24.65, 10.49, { commercial: 1.2, suburb: 0.8 }, { max: 3, civic: true }),
  T('shop_petrol', 27.57, 21.15, 6.74, { suburb: 0.8, works: 1, commercial: 0.6 }, { max: 3, civic: true }),
  T('shop_market', 44.94, 42.55, 9.25, { suburb: 1, commercial: 0.8, works: 0.6 }, { max: 2, civic: true, estate: true }),
  T('shop_konbini', 15.9, 17.81, 12, { residential: 1.2, commercial: 1.2, terrace: 0.6 }, { max: 8, civic: true }),
  T('shop_cinema', 20.68, 34.74, 20.67, { commercial: 1, downtown: 0.8 }, { max: 2, civic: true }),
  T('shop_cars', 30.75, 29.35, 10.25, { works: 1, commercial: 0.7, suburb: 0.4 }, { max: 2, civic: true }),
  T('shop_books', 15.52, 14.82, 18.29, { oldtown: 1.2, commercial: 1.2, terrace: 0.8 }, { max: 6 }),
  T('shop_halls', 30.4, 41.2, 13.07, { oldtown: 1, terrace: 0.6, commercial: 0.6 }, { max: 1, civic: true }),
  T('civic_school', 45.79, 39.11, 18.05, { terrace: 1, residential: 1, suburb: 1 }, { max: 2, civic: true, estate: true }),
  T('civic_hospital', 56.43, 46.15, 38.25, { residential: 1, commercial: 0.8 }, { max: 1, civic: true, estate: true }),
  T('civic_fire', 27.3, 24.15, 20.75, { works: 1, residential: 1, commercial: 0.6 }, { max: 2, civic: true }),
  T('civic_police', 27.88, 26.97, 19.05, { commercial: 1, residential: 0.8, downtown: 0.6 }, { max: 2, civic: true }),
  T('civic_museum', 46, 40.5, 24.97, { oldtown: 1, commercial: 0.8, downtown: 0.8 }, { max: 1, civic: true, estate: true }),
  T('civic_station', 41, 67.25, 20.67, { commercial: 1, works: 0.8, residential: 0.6 }, { max: 1, civic: true, estate: true }),
  T('civic_stadium', 79.2, 65.6, 13.1, { works: 1, suburb: 1, residential: 0.6 }, { max: 1, civic: true, estate: true }),
  T('civic_townhall', 32, 25.29, 44.47, { oldtown: 1.4, commercial: 0.8, downtown: 0.5 }, { max: 1, civic: true }),
  T('home_paris', 22.2, 17, 26.54, { oldtown: 1.4, commercial: 1, terrace: 0.5 }),
  T('home_canal', 18.74, 15.6, 18.19, { oldtown: 2, terrace: 0.8 }),
  T('home_timber', 18.84, 14.3, 16.33, { oldtown: 2 }),
  T('home_machiya', 11.01, 17.04, 9.15, { oldtown: 1.2, garden: 1 }),
  T('home_anime', 14.72, 15.77, 8.65, { garden: 2, suburb: 1.2 }),
  T('home_danchi', 33.3, 18.12, 17.8, { residential: 1.4, works: 0.4 }),
  T('home_villa_white', 31.41, 25.28, 12.75, { suburb: 1.4, garden: 0.8 }),
  T('home_bungalow', 19.72, 22.15, 8.64, { suburb: 1.4, garden: 1.6 }),
  T('home_family', 23.15, 23.66, 11.29, { suburb: 1.6, garden: 1.4 }),
  T('home_loggias', 25.62, 19.24, 28.22, { residential: 1.8, commercial: 0.5 }),
  T('home_mansion', 23.8, 17.8, 23.99, { oldtown: 1, terrace: 1.2, residential: 0.8 }),
  T('home_courtyard', 17.2, 16.3, 8.64, { garden: 1.6, oldtown: 0.6, suburb: 0.6 }),
  T('works_warehouse', 21, 20.44, 19.71, { works: 2 }),
  T('works_factory', 38.3, 30.15, 25.65, { works: 1.4 }, { max: 3 }),
  T('works_greenhouse', 30, 26, 9.54, { garden: 0.7, works: 0.6, suburb: 0.3 }, { max: 3 }),
];

/** Index of a model in the list, that is its building variant. */
export const variantOfModel = (model: string): number => BUILDING_TYPES.findIndex((t) => t.model === model);
