# From the file to the world

## 1. Catalogue (`apps/web/src/xr/shapes/model-catalog.ts`)

- `MODELS['recipe:<name>'] = { file, forward: 'x', natural: true, scale }`. `natural` keeps the colours of the model. `forward: 'x'` for everything made with the kits.
- `MODEL_VARIANTS['recipe:<name>']`: other files drawn in turn for the same kind (three cottages).
- `parts`: the older file whose named parts and morphs the object editor opens, when the new one has none (cottage, elephant). Keep that file.
- City buildings have no recipe: `AUTHORED_BUILDING_SIZE[file] = { fill, minAspect, maxAspect }` = share of the lot, height / longest side (both the real one: a building is never stretched).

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
| Zoo and funfair, tour craft, ride cockpit | `zoo-view.ts`, `tour-view.ts`, `ride-cockpit.ts` | older models: give them `MatterSwarm` or `addMatter` when their models are remade |

A view that loads a file with matters must call `hasMatter` and use one of these: with a plain material it looks like flat paint, all levels of detail drawn on top of each other.

Movement: `SWIM_MODES` / `SWIM_BODY` in `polished-materials.ts` bend the body in the shader (tail, fluke, wing, pulse, plant, spin). The numbers in `SWIM_BODY.spin` (height of the hub, plane of the sails)
belong to one model: change them with it.

## 4. Levels of detail (`lod-twins.ts`)

`_lod`: 0 at any distance, 1 up to about 350 m, 2 near only, 3 everywhere **but** near. `far_away` gives it by the width of each part (45 cm, 10 cm). Give it yourself where it guesses wrong: `k.ranked(0, lambda: ...)`.
Cars and animals: `k.stand_in(field, lo, hi)` last; it is the closed volume in the average colours, rank 3. Trees also have a portrait on cards: after any change of a tree, `look.cjs --cards apps/web/public/textures/tree-cards.webp`.

## 5. Tests (all of them, side by side)

```
cd apps/web
npx tsc --noEmit -p .   &   npx eslint src/xr/shapes src/xr/views   &   npx vitest run src/xr/shapes src/xr/views   &   npx vitest run src/engine src/features/template-editor   &   wait
~/.venvs/bpy/bin/python -m unittest discover -s .kiro/skills/realistic-objects/tests      # from the root: the guide is true
```
`asset-budget.test.ts` holds the weight, `model-catalog.test.ts` that each file exists and has its matters, `town-districts.test.ts` one building per lot.
