---
name: city-plan
description: Plan a town like a real one - quarters (offices, shops, old town, terraces, flats, suburbs, gardens, works), streets at uneven distances, a public building of each kind (town hall, school, hospital, station, stadium...), forecourts and gardens, no twin next to its twin - and give it many types of buildings. Holds the generator (`engine/city-plan.ts`), the list of building types (`engine/building-types.ts`), the picture of a plan from above (`scripts/city/plan.sh`), the numbers to reach, how to add a type or a quarter, the faults met and their cure, and the tests. Use whenever a town looks repeated, empty, too regular or false, when houses are all alike, when a building, a shop or a kind of house is added, or when a city, a village, a street plan or a district is asked for. Invoke automatically when this applies, without being asked, whatever the agent.
---

# A town with a plan

The owner's order: **"many houses and objects are the same, it is not normal as in real towns; a good plan, as realistic as possible, as in the great
open-world games; the most elements"**. The model of each building is made with the skill `realistic-objects`; this one says **what stands where**.

## 1. What makes a town believable (read before touching the code)

1. **Quarters.** One walks from towers to shops, to flats, to rows of houses, to gardens. Nobody mixes a villa and a tower.
2. **No twins.** Two buildings of one type never stand within 48 m, and rarely within 260 m. Repetition is what the eye sees first.
3. **Everything once.** A town has one station, one town hall, one stadium, one or two schools. They are placed **before** the rest, each in its best block.
4. **Real size.** One plate unit is `METRES` = 40 m, for every building; heights are never stretched. A burger house is 10 m high beside a tower of 170 m.
5. **Fronts on the street**, wall to wall in the old town and the shopping streets, with gaps and front gardens in the suburbs.
6. **Uneven streets**: blocks short in the middle, long outside, none like the next.
7. **The ground tells the quarter**: slabs between shops and offices, concrete at the works, grass elsewhere (`QUARTER_GROUND` in `city-geometry.ts`).
8. **Each building brings its forecourt** in its own file: car park of the market, pumps of the petrol station, garden wall, playground, parked cars, trees. It is what fills a street.
9. **Emptiness is planned too**: parks, a square before the museum. An empty lot by accident looks like a fault.

## 2. The files

| File | Holds |
|---|---|
| `apps/web/src/engine/building-types.ts` | `BUILDING_TYPES`: one line a model: size in metres `w d h`, how gladly each quarter takes it (`in`), `max` in a town, `civic` (placed first), `estate` (a block for itself). **New lines at the end only**: the place in the list is the variant number |
| `apps/web/src/engine/city-plan.ts` | `QUARTERS` (share built, gap, distance to the pavement, parks, trees), `unevenLines`, `quarterOf`, `Dealer` (who comes next), `placeCivic`, `layBlock`, `layPark`, `halfSizes`, `boxGap` |
| `apps/web/src/engine/coast.ts` | Plan `coast`: the town of an island. Streets and lots are cut to the coast (`offTown`), a road follows the shore, one side is a harbour; details in the skill `world-landscape` § 6 |
| `apps/web/src/engine/city.ts` | `buildCity`: streets, river, blocks, then hands the blocks to the plan. `ZONED_CITIES`: the templates that have a plan |
| `apps/web/src/engine/transit.ts` | The metro and the cable car: `lotOnCorridor` takes away what stands under a track, measured on the real walls; low houses stay under the cable car |
| `apps/web/src/xr/shapes/model-catalog.ts` | Reads `BUILDING_TYPES`: nothing to write there for a new type |
| `scripts/city/plan.sh OUT.png [SEED] [TEMPLATE]` | The plan from above in 5 s, one colour a quarter, the number of each type, a dot on the front side, and the figures |

Order in which a town is made: lines of the streets → quarter of each block → parks → civic buildings (largest first, best block) → each block side by side
(`layBlock`: the dealer gives the next type that fits the length left, then the row is spread to fill the street) → trees in the courts → what is under a track is taken away.

## 3. Numbers to reach (seeds 1, 7, 42 and 99, after task 2.78)

| | Before | Now | Never under |
|---|---|---|---|
| Buildings | 410 | 280 to 340 | 250 |
| Types met in one town | 21 | 67 to 70 of 72 | 60 |
| Nearest twins | wall to wall | 43 to 54 m (36 after spreading) | 36 m |
| Civic types present | none | all | all |

`scripts/city/plan.sh` prints them. "missing:" may name towers (one centre cannot hold ten kinds), never a civic building.

## 4. Add a type of building

1. Make the model with `realistic-objects`. Closest scripts: `build_shops.py`, `build_civic.py`, `build_homes.py` on `quarter_kit.py` (façades by rows of
   windows, car parks, cars, masts, zinc attics, saw-tooth roofs, hedges, bins...). The front looks at -Y in Blender, the forecourt is part of the model.
   Wider than 80 m or deeper than 68 m does not fit a block: scale the line down in `BUILDING_TYPES` (the stadium stands at 0.85).
2. `scripts/blender/tools/ship.sh NAME`, then `node scripts/blender/tools/dims.cjs apps/web/public/models/NAME.glb` for the size.
3. One line at the **end** of `BUILDING_TYPES`. Choose the quarters by asking "where did I last see one?". `civic: true` only if a town without it is wrong
   (at most twenty lines: they take the best places from the others). Give `max` to anything one notices at once.
4. `scripts/city/plan.sh` for four seeds. The type must show up; no quarter may drop under six types without `civic`.
5. Tests (§ 6), row in `apps/web/public/models/LICENSE.md`, pictures from above and from the street (§ 5).

**Brands**: never a real one (they are trademarks), always an invented one with its own colours and letters: BIG SUNNY burgers, AURORA petrol, GREENMART,
KOBAN 24, LUMEN cinema, VOLTA cars, PAGE & PLUME books, NORTHLIGHT WORKS.

## 5. Look at it

```bash
. scripts/blender/tools/env.sh
scripts/city/plan.sh $WORK/plan.png 42                                                        # the plan
node scripts/blender/look/look.cjs $WORK/air.jpg --size 1500x850 --time day "@town=living-city:5,3.2,6.5,0,0.4,0:50"      # from the air
node scripts/blender/look/look.cjs $WORK/street.jpg --size 1500x850 --time sunset "@town=living-city:2.0,0.10,4.8,2.0,0.22,0:50"  # from a crossing
```
From the air judge: are the quarters visible, is anything repeated, is there a hole? From the street: fronts to the pavement, forecourts on the
ground and not under it, nothing in the road, a different house at every step. `:50` is the second of the song: buildings come with the notes, before 40 s the town is half empty.

## 6. Tests

`apps/web/src/engine/city-plan.test.ts` (dealer, streets, walls, enough types for each quarter), `templates/default/living-city-zones.test.ts` (whole towns:
civic buildings present, no twin next door, no overlap, fronts on the street, same seed same town), `engine/transit*.test.ts`, `xr/shapes/model-catalog.test.ts`:
`cd apps/web && npx vitest run src/engine/city-plan.test.ts src/engine/transit src/templates/default src/xr/shapes`; and
`python3 -m unittest discover -s .kiro/skills/city-plan/tests`.

## 7. Faults met, and the cure

| What was seen | Why | Cure |
|---|---|---|
| The same red house at every corner | Variant drawn at random for each lot | The `Dealer`: the chance falls with the cube of the distance to the nearest twin |
| Twins 28 m apart although 48 was asked | Rows are spread out after the deal | `note()` returns the place kept by the dealer, and the row moves it too |
| A third of the town gone under the tracks | Circles round long buildings | Real walls: `segmentHitsBox`, `boxGap` |
| Village chapel missing from five villages | Kinds that come late found every lot taken | `placerFor` in `spawn-plan.ts` keeps the last lots for them |
| A town of small huts and giants | Every lot stretched to its plot | `Lot.side`: the longest side in real metres, no random shrinking |
| Forecourts under the grass | Buildings stood at 0, the ground of a block at 0.006 | `BLOCK_LEVEL` in `structure-view.ts` |
| Grass between skyscrapers | One ground for all blocks | `QUARTER_GROUND` |
| Houses with their back to the street (three in four) | on the grid towns the turn of a house was drawn at random | `city.ts`: a house looks at the street of its gate, corner lots take turns |
| One model for a whole village (task 2.88) | the recipe had one model | `TOWN_HOUSES` and `dealHouses` in `engine/town.ts` (skill `realistic-objects`, `WIRING.md` § 1b) |
| A garish lawn in a haunted town (task 2.89) | one green for the parks of every world | `CityTone.park`; the template says it with `wildParks` (`engine/city.ts`). Keep a green: the shader knows grass by its flat colour |
| A quarter with two types only | Types listed for the rich quarters only | The test asks for six types in each quarter |

### 7b. The ground seen from the pavement (task 2.86: look at every town at eye height, not only from above)
| Seen | Why | Cure |
|---|---|---|
| Bright green line along the kerb | the road was drawn *above* the pavement, so one saw the meadow under its edge | `city-geometry.ts`: pavement 6 cm above the road (`Y_PAVE`), a stone kerb with a face (`kerb`), pavement laid round the yard and never under it |
| Bare grey pavement, violet asphalt | palettes of night darkened and tinted the ground (`gain` 0.62), so the shader no longer knew a slab from a road | under an open sky the ground keeps its true colours (`toneOf`), the light of the hour does the rest |
| Zebra like a row of tiles | bars 70 cm long | bars of 2.4 m by 40 cm, lines of the road stop before them, paint worn in patches |
| Asphalt like wool | one noise, too large | chippings of 13 and 29 mm, patches where the road was opened, tarred cracks near the eye only |
| Bicycle on the lawn (island) | blocks went on to the middle of the coast road and now cover it | blocks end at its town side (`coastKerb`) |
| Villages whose lanes cross the blocks | a raised block would hide the lane | `level`: no kerb there, everything flat |
| Boat sailing through a wood (lake-isle) | hills were set at a share of the plate, the lake is wider | hills start behind the far bank (`territory-geometry.ts`), test in `street-ground.test.ts` |

### 7c. Old streets (task 2.87)
Every world that is not a modern city (villages, citadel, haunted hollow, fairy realm) has `oldStreets(template)`:
- carriageway of setts: colour `SETTS` in `city-geometry.ts`, drawn by `ground-glsl.ts` (16 by 11 cm, rows in bond, domed heads, moss in the joints, each stone its own grey). The shader knows the surface **by its flat colour**: keep that grey between the asphalt and the slabs;
- no painted line, no zebra, no traffic light (`city-view.ts`), no road plaque nor tall green sign; the roads out of the town are beaten earth (`territory-geometry.ts`, `look.old`). Test: `old-streets.test.ts`;
- lawns seen from eye height need tufts, not only noise: `mwTuft` (cells of 8 and 31 cm, each its own green), faded before it is finer than a pixel. When the shader changes, raise the number in the cache key of `reveal-material.ts` and `open-ground.ts`.

## 8. Not done yet

`haunted-hollow` has no quarters either, but its ten types are dealt by `dealHouses` (twins 39 m apart or more, two manors in a town). The other
villages can have the same: a list in `TOWN_HOUSES`. `new-york-skyline`, `rustic-village` and `enchanted-realm` still deal their houses without quarters: give them their own list of types
(`Dealer` takes any list) before adding them to `ZONED_CITIES`.
