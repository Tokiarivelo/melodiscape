/**
 * The objects a song can make in front of the listener (spec 19, task 2.84). `id` is the file in `public/models`, the picture in `public/making` and the
 * message `making.object.<id>`; the first one is the one shown when nobody chose.
 */
import type { AssemblyKind } from './assembly';

export const MAKING_GROUPS = ['machine', 'road', 'water', 'air', 'homes', 'landmarks'] as const;
export type MakingGroup = (typeof MAKING_GROUPS)[number];

interface MadeObject {
  readonly id: string;
  readonly group: MakingGroup;
  /** `machine`: a file of separate pieces; the others: a model of the worlds, cut in pieces when it is read. */
  readonly kind: 'machine' | AssemblyKind;
  /** Colour of the coachwork, for a model that takes one. */
  readonly paint?: string;
}

export const MAKING_OBJECTS = [
  { id: 'making_clock', group: 'machine', kind: 'machine' },
  { id: 'car_sedan', group: 'road', kind: 'vehicle', paint: '#a01018' },
  { id: 'car', group: 'road', kind: 'vehicle', paint: '#e8590c' },
  { id: 'car_suv', group: 'road', kind: 'vehicle', paint: '#2f6f5e' },
  { id: 'car_city', group: 'road', kind: 'vehicle', paint: '#e2b714' },
  { id: 'cab_taxi', group: 'road', kind: 'vehicle' },
  { id: 'car_police', group: 'road', kind: 'vehicle' },
  { id: 'van_ambulance', group: 'road', kind: 'vehicle' },
  { id: 'van_delivery', group: 'road', kind: 'vehicle', paint: '#e9ecef' },
  { id: 'fire_engine', group: 'road', kind: 'vehicle' },
  { id: 'lorry_box', group: 'road', kind: 'vehicle', paint: '#a01018' },
  { id: 'bus_city', group: 'road', kind: 'vehicle' },
  { id: 'bus_double', group: 'road', kind: 'vehicle' },
  { id: 'metro_head', group: 'road', kind: 'vehicle' },
  { id: 'cable_cabin', group: 'air', kind: 'vehicle' },
  { id: 'boat_sail', group: 'water', kind: 'vehicle' },
  { id: 'boat_fishing', group: 'water', kind: 'vehicle' },
  { id: 'boat_speed', group: 'water', kind: 'vehicle' },
  { id: 'boat_tug', group: 'water', kind: 'vehicle' },
  { id: 'boat_ferry', group: 'water', kind: 'vehicle' },
  { id: 'boat_cargo', group: 'water', kind: 'vehicle' },
  { id: 'plane_airliner', group: 'air', kind: 'vehicle' },
  { id: 'plane_light', group: 'air', kind: 'vehicle' },
  { id: 'plane_sea', group: 'air', kind: 'vehicle' },
  { id: 'heli_city', group: 'air', kind: 'vehicle' },
  { id: 'balloon_hot', group: 'air', kind: 'vehicle' },
  { id: 'airship', group: 'air', kind: 'vehicle' },
  { id: 'villa_concrete', group: 'homes', kind: 'building' },
  { id: 'villa_sunset', group: 'homes', kind: 'building' },
  { id: 'villa_terraces', group: 'homes', kind: 'building' },
  { id: 'home_machiya', group: 'homes', kind: 'building' },
  { id: 'home_timber', group: 'homes', kind: 'building' },
  { id: 'home_canal', group: 'homes', kind: 'building' },
  { id: 'home_paris', group: 'homes', kind: 'building' },
  { id: 'home_family', group: 'homes', kind: 'building' },
  { id: 'arch_twist', group: 'landmarks', kind: 'building' },
  { id: 'arch_garden_tower', group: 'landmarks', kind: 'building' },
  { id: 'arch_copper_block', group: 'landmarks', kind: 'building' },
  { id: 'civic_station', group: 'landmarks', kind: 'building' },
  { id: 'castle', group: 'landmarks', kind: 'building' },
  { id: 'village_chapel', group: 'landmarks', kind: 'building' },
  { id: 'village_windmill', group: 'landmarks', kind: 'building' },
  { id: 'sea_lighthouse', group: 'landmarks', kind: 'building' },
  { id: 'works_factory', group: 'landmarks', kind: 'building' },
] as const satisfies readonly MadeObject[];

export type MakingObjectId = (typeof MAKING_OBJECTS)[number]['id'];

/** The object of that name, or the first one. */
export const makingObject = (id: string | null): MadeObject & { readonly id: MakingObjectId } => MAKING_OBJECTS.find((o) => o.id === id) ?? MAKING_OBJECTS[0];
