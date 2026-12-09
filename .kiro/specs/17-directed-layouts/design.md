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

## As built

To be filled at the end of the phase.
