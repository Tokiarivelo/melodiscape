# Design — 17 directed layouts

## Overview

```
web: song + template + plan ──POST /layout {template, plan, regenerate?}──▶ API DirectLayout
                                                                             │ key = (scope, template id, plan*)
                                                     stored, same inventory ─┤──▶ return it (no model call)
                                                                             └──▶ model (Muse contributor) → validate
                                                                                  → mock if invalid / over cap
                                                                                  → seed, store, return
web edits (map, patches) ──PUT /layout {template, plan, layout}──▶ owner only → validate → store (edited)
```
`plan*` is the base plan for a town or a city, and none for every other world kind (requirement 1.2).

## World kind on the API (`director/application/world_kind.py`)

Mirror of the web engine (`engine/town.ts`, `engine/world-plan.ts`), kept equal by a test that parses `town.ts`:

| Kind | Rule |
|---|---|
| `city` | a mapping spawns `building` (not the plate template `neon-nocturne`) |
| `town` | a recipe of town class `building` (`TOWN_RECIPE_CLASS`) |
| `reef` | grounded (benthic) objects and `fx.environment == "underwater"` |
| `realm` | grounded objects, any other environment |
| `open` | none of the above: no layout |

Inventory roles gain the town classes: a town recipe has role `town_building`, `town_garden`, `town_monument` or
`town_roadside` (schema `ObjectRole`).

## Schema

- `LayoutStep.district`: `core | mid | edge | null`, the band of the town a step's objects stand in (town and city).
- `LayoutRequest` / `DemoLayoutRequest`: `plan: PlanId | null`, `regenerate: bool = false`.
- `LayoutSaveRequest` (`PUT /api/projects/{id}/layout`): `template`, `plan`, `layout`.
- `LayoutResult`: `stored: bool` (read from the store, no model call), `edited: bool`.

## Store (`director/infrastructure/sqlalchemy_layout_store.py`, migration `0009_world_layouts`)

Table `world_layouts`: `scope` (`project:<id>` or `demo:<audio hash>`), `template_id`, `plan` (`""` = none),
`inventory_digest` (sha256 of the inventory kinds, so an edited template gets a new layout), `layout_json`,
`provider`, `model`, `prompt_version`, `edited`, `updated_at`. Primary key `(scope, template_id, plan)`.
Port `LayoutStore` (`get`, `put`) in `director/application/ports.py`.

## Use case `DirectLayout`

1. Normalise the plan (requirement 1.2), compute the inventory and its digest.
2. Not `regenerate` and a stored row with the same digest that still validates → return it (`stored=true`).
3. Else ask the providers of the fallback chain (spend cap per song, timeout), validate (`parse_layout`); the mock
   writes the layout when none answers.
4. Set `seed` = hash(audio hash, template id, plan) when the layout has none; store; return.

`SaveLayout` (owner of the project only): validate against the template, keep the stored seed when the saved layout
has none, store with `edited=true`.

## Prompt `layout-v3`

Adds the world kind, the base plan and its shape in words (`ring`: a grid town; `citadel`: a keep on a hill inside
walls…), the town classes, and the `district` rule: civic and tall buildings in `core`, houses in `mid`, farms,
windmills and fences at the `edge`; gardens spread over every band; monuments in `core` or `mid`.

## Mock (`mock_layout`)

- Reef and realm: unchanged (patches by theme from the centre out, golden-angle spiral).
- Town: a step per town recipe, weights by class (houses 3, rare buildings 0.5–1, gardens 1.5, roadside 0.8,
  monuments 0.3), districts from a name table (chapel, tavern, castle, manor: `core`; windmill, well, fences: `edge`;
  the rest `mid`).
- City: the built-in mix (unchanged), buildings `core` first.

## Engine (`engine/spawn-plan.ts`)

In a town, a note whose step names a district takes the next free spot of its class in that band of the plan
(`PlanBand`, or the town's three districts by distance); spots stay unique (a claimed set), and the class pool is
used when the band is full.

## Web

`useDirectedLayout(source, template, plan)` keys by `(source, template id, plan*)`, sends the plan, exposes
`regenerate()` and `save(layout)`, and keeps the derived layout while the request runs. The player's world menu gets
"Regenerate layout". The map creator's save on a project writes the layout with `PUT`.

## As built (phase 1, 2026-12-09)

- Steps without a district stand in every district (houses, gardens): a step naming `core` would otherwise make the
  whole centre a chapel. The mock and `layout-v3` follow it; only landmarks get `core` / `edge`.
- A spot's district is its rank in the class pool (first 26 % core, last 42 % edge), not the lot's own district: a
  plan's built lots may have no edge band (its outskirts are farmland).
- The engine keeps every spot (and the span a note owns) and swaps the object of the same class for the one of the
  spot's district (`Placed.kind`), so lot counts, construction and walk-camera companions are unchanged.
- A stored mock layout is offered to the models at the next request (written only if a model answers); the rate limit
  runs only before a model call, and a limited request reads the stored layout back.
- The web keys its cache by (song, template id, plan for a town or a city); the plan comes from
  `template.generators.plan` (the picker's `withPlan`).
- Live check (`apps/web/scripts/layout-live-check.mts`, song `01a22849…`): Muse wrote Kiroween Pumpkin Night for
  `ring` and `citadel` (~20 s each, different seeds), and both read back stored (40–70 ms, same seed). The other
  templates were refused by the dev API's director rate limit (`DIRECTOR_RATE_LIMIT_PER_HOUR`): rerun once the
  window passes.
- Editing a song's layout in the player is phase 2 (the map creator edits templates, not songs).

## As built (phase 2, 2026-12-09)

- `features/director/lib/layout-edit.ts`: pure edits (step weight 0–10, district or everywhere, patch x/z in −1..1 and
  radius 0.05–0.6), each returns a new layout. `useDirectedLayout` keeps a draft per combination: `edit` shows it in
  the world at once, `discard` drops it, `save()` sends it (`PUT /projects/{id}/layout`), a regenerate drops it.
- `LayoutEditor` sits in the player's World tab (both pages): one slider per step, a district choice in towns, three
  sliders per patch in reefs and realms; Save / Undo / New AI layout. The demo song is read only (still regenerable).
  Signed out, a save shows "Sign in to save this layout" (`AUTH_REQUIRED`).
- The area is marked `data-own-arrows`: the player shortcuts and the walk keys leave the arrow keys to its sliders
  (before, ←/→ on a focused slider seeked the song instead of moving it).
- "Generate world with AI" (`DirectorPanel embedded`) is back in the same tab (task 2.2); a new AI template is selected.
- Placing one object (task 2.3, done in phase 3's branch): see below.

## As built (phase 3, 2026-12-09)

Live check with the spend cap at 10 USD (every template × ring/citadel, Muse `muse-spark-1.3-contributor`, 13–22 s a
layout, stored reads 30–90 ms): Muse often listed 1–4 objects of 12 (a village of cottages only), the same object twice
(tree 2 then tree 10), long decimals, and left chapels and windmills in every district; one call passed 30 s.
`complete_layout` (`director/application/layout.py`) now fixes every model layout, at write time and when a stored one
is read (so layouts stored before need no new call): twins merged, weights rounded, landmark districts from the mock,
forgotten objects added with the mock's step. An owner's edit is returned as saved. Prompt `layout-v4` asks for every
object once. `DIRECTOR_TIMEOUT_SEC` default 45.

### Placing one object (task 2.3)

Each object row of the editor has a drag handle (`OBJECT_DRAG_TYPE`, the template editor's drop) and a Place button
(keyboard: at the centre). The player's `WorldView` gets `onObjectDrop` when the layout is editable, and
`useDirectedLayout().place` adds a `layout.placed` entry to the draft (map model `placeObject`: fresh id, clamped to
±64 m, unknown recipes refused). Placed objects are listed with left-right / front-back sliders (±40 m) and a remove
button. The API keeps a placed object only if its recipe belongs to the template (`parse_layout`). Live check: Place,
a drag onto the world and Undo all worked on the dev server.
