# From the file to the world

## 1. Catalogue (`apps/web/src/xr/shapes/model-catalog.ts`)

- `MODELS['recipe:<name>'] = { file, forward: 'x', natural: true, scale }`. `natural` keeps the colours of the model. `forward: 'x'` for everything made with the kits.
- `MODEL_VARIANTS['recipe:<name>']`: other files drawn in turn for the same kind (three cottages).
- `parts`: the older file whose named parts and morphs the object editor opens, when the new one has none (cottage, elephant). Keep that file.
- City buildings have no recipe: `AUTHORED_BUILDING_SIZE[file] = { fill, minAspect, maxAspect }` = share of the lot, height / longest side (both the real one: a building is never stretched).

A file never carries the name of a shape kind (`airplane`, `car`...) unless it is what that kind draws: the kind wins.

## 1b. One recipe, many houses in a town (`TOWN_HOUSES` in `engine/town.ts`)

A building recipe of a town may stand for a whole list of houses. One line each: file, longest side and height in metres (`dims.cjs`), `share` (how often) or `at` (a landmark: its places in the ranking
of the lots), `fenced` when the model has its own fence. **New lines at the end only**: the place in the list is the variant number. `MODELS` and `MODEL_VARIANTS` are derived from it, `dealHouses` deals it
(no twin within 45 m while another type is left), and each house stands at its true height. Still by hand: the file in `MODEL_FILES` (`xr/object-catalog.ts`), its row in `LICENSE.md`. Test: `town-houses.test.ts`.

## 1c. Life of the sea

`sea(file, scale)` in the catalogue gives `lodSide: 14` (the side, in metres, that the levels of detail reckon with) to small things shown large and by the hundred. Under water `modelKindOf(kind, true)` replaces
hills, crystals, spikes and towers by rocks of the reef: a new built-in kind used in a sea needs its row in `REEF_STAND_INS`. What must stay rare goes in `RARE_IN_REEF` (`engine/world-plan.ts`).

## 2. One metre is one metre

`TOWN_METRE` = 0.04 plate units. An object is fitted to the footprint of its recipe, capped by its class (`TOWN_MAX_FOOTPRINT` in `engine/town.ts`: building .64, garden .8, monument .92,
roadside .56, free .68), times `TOWN_RECIPE_SCALE`, times `scale`. So `scale = longest side in metres * 0.04 / (min(recipe footprint * .98, cap))`. Example: the mushroom house, 9.3 m, recipe .6:
9.3 * .04 / .588 = .63. Then look at it in the town beside a lamp post (about 6 m) and a car (4.3 m). A very large thing (castle, 74 m) stays under one lot and a half: the only accepted lie.

## 3. Who draws it

| Where | Drawn by | State |
|---|---|---|
| Buildings, recipes, cars, trees of a world | `views/structure-view.ts` with `matterBuilding` / `matterProp` and `LodTwins` | done |
| Lamps, signals, fences, any crowd outside the notes | `views/matter-swarm.ts` `MatterSwarm` | done |
| Trains, cable car | `views/transit-view.ts` | done |
| Trees and mountains round the town | `views/horizon-view.ts` | done |
| Fleet on the water and in the air, shore | `views/fleet-view.ts`, `views/shore-view.ts` | done; which airships and planes a song sees is dealt in `aircraftOf` (`engine/fleet.ts`: `AIRSHIPS`, `LINERS`); propellers turn in the shader: place, radius and speed in `engine/propellers.ts` (`xr/shapes/spin.ts`) |
| A vehicle seen from its seat | `views/ride-cockpit.ts` (see § 6) | done |
| Zoo and funfair | `zoo-view.ts` on `MatterSwarm` | done |
| Tour craft (worlds without a town) | `tour-view.ts` | `MatterSwarm`, one for each craft (every pod is another one: `podCraft`), one for each thing that turns (`TOUR_SPINNERS`); sizes and cabin of each in `TOUR_VEHICLES` (`engine/tour.ts`); the ridden pod is left out (`ridden.ts`), its cabin is the same file |

A view that loads a file with matters must call `hasMatter` and use one of these: with a plain material it looks like flat paint, all levels of detail drawn on top of each other.

Movement: `SWIM_MODES` / `SWIM_BODY` in `polished-materials.ts` bend the body in the shader (tail, fluke, wing, pulse, plant, spin). The numbers in `SWIM_BODY.spin` (height of the hub, plane of the sails)
belong to one model: change them with it.

## 4. Levels of detail (`lod-twins.ts`)

`_lod`: 0 at any distance, 1 up to about 350 m, 2 near only, 3 everywhere **but** near. `far_away` gives it by the width of each part (45 cm, 10 cm). Give it yourself where it guesses wrong: `k.ranked(0, lambda: ...)`.
From afar the app draws `NAME.lod`, fewer triangles of the same file for four distances, made by `scripts/blender/lods/build.mjs NAME` (`ship.sh` runs it). A model without it still works, only heavier.
Cars and animals: `k.stand_in(field, lo, hi)` last; it is the closed volume in the average colours, rank 3. Trees also have a portrait on cards: after any change of a tree, `look.cjs --cards apps/web/public/textures/tree-cards.webp`.

## 5. Tests (all of them, side by side)

```
cd apps/web
npx tsc --noEmit -p .   &   npx eslint src/xr/shapes src/xr/views   &   npx vitest run src/xr/shapes src/xr/views   &   npx vitest run src/engine src/features/template-editor   &   wait
~/.venvs/bpy/bin/python -m unittest discover -s .kiro/skills/realistic-objects/tests      # from the root: the guide is true
```
`asset-budget.test.ts` holds the weight, `model-catalog.test.ts` that each file exists and has its matters, `town-districts.test.ts` one building per lot.

## 6. A vehicle seen from its seat (task 2.82)

| Step | Where |
|---|---|
| 1. Model it, true metres, nose +X, right +Z in the app (Blender -Y), turning parts in files of their own | `scripts/blender/build_cabins.py`, `cabin_kit.py` |
| 2. Its row: file, moving parts, gaze, room (box, window band, posts, roof) for the sun, lamps, fire | `views/ride-cabins.ts` |
| 3. The eye of the traveller, in metres of the model; for a craft of the fleet: which file, where its middle is, its length | `engine/ride-seats.ts` (`RIDE_EYES`, `CRAFT_CABINS`) |
| 4. The pictures of its film: name, inside or outside, eye and aim at the first and the last picture | `engine/ride-shots.ts` |
| 5. Its name on the button, in three languages | `NavigationControls.tsx` (`ROUTE_LABELS`), `world.json` `nav.route.*` |

- **Its own depth** (`seatDepth`): a metre is 0.04 of a plate unit, the camera cuts what is nearer than about 4 real metres. From the seat, the cabin is drawn with its own near plane (8 cm) in the first
  1/200 of the depth range. A larger share lets the town behind show through as dotted lines on the seats.
- **Its own sun** (`shapes/cabin-light.ts`): one ray from each pixel to the box of the room; it passes through the window band, stops at posts and roof.
- **The town's own copy is not drawn** while its cabin is (`views/ridden.ts`): a view that draws a ridden vehicle must ask `isRidden(x, z, t)`.
- **The head** (`navigation-controller.ts` `stepRide`): rests a few degrees below the horizon, looks into the bend, takes 55 % of the lean, moves 9 mm with the road; nothing of it when motion is reduced.
- **The film** (`setRideCinema`): a cut every 16 beats, never under 5 s; `filmClear` (`engine/ride.ts`) sends an outside shot back to the seat when a house, a column or the mountain is in the way. A drag gives the camera back.
- **An aircraft of a town** is its own cabin (`FLYERS` in `ride-cabins.ts`): add its kind to `FLYER_KINDS`, its row to `CRAFT_CABINS`, `FLYER_SIZES` and `FLYERS`, its name in three languages. A test boards every craft of every deal.
- **Needles and horizons** (2.99): the build writes `NAME.life.json` beside the file (each dial, horizon and place of a person, from the kit). After a build: `$PY scripts/blender/tools/life.py`, which
  gathers them in `engine/cabin-life.json`; `views/cabin-dials.ts` turns the needles in the vertex shader from speed, height and heading.
- **Walking inside** (2.100): after any change of a cabin or of its eye, `node scripts/blender/tools/decks.mjs $PACK_MODULES [KIND]` measures again where a body can stand (`engine/cabin-decks.json`). `--show` prints the
  plan. Look: `"@deck=airship:180,0,70,X,Z"`, standing at the free place nearest to X, Z.
- **Driving** (2.101): the class and the figures of a new kind in `PILOTS` (`engine/pilot.ts`); a view that draws the vehicle must ask `drivenPose` (`views/ridden.ts`) before its own route.
- **Look**: `look.cjs OUT.jpg "@seat=plane:0,0,62"` (empty sky, quick) then `"@town=coral-bay/plane/wing:0,0:58"` (true world, every shot by its name, at second 58). It says when the film would refuse the shot.
