---
name: world-template
description: Create, edit or review a Melodiscape template (palette, terrain, staff, shapes, mappings, fx) and check the default world, the Living City of the demo. Use when authoring store templates, the default or Halloween template, or when a rendered world does not look like its template. Invoke automatically when this applies, without being asked, whatever the agent.
---

# World template

Rules: `product.md` (default look), `tech.md` (templates are data). Contract: `music-world.template.v1`.

## Authoring

0. Load the **`world-base`** skill first: every template stands on the same base (wide world, spots from the centre, one scale, one timing); this skill only covers what a template adds on top.

1. Start from `apps/web/src/templates/default/living-city.json`; give a new kebab-case `id`, a `name`, a `license`
   from the allowed list.
2. Only use enum values from the schema; colors as `#rrggbb`; mappings evaluated in order (first match wins) — put the
   most specific rules first and end with a catch-all.
3. Validate: `pnpm -C apps/web exec vitest run src/templates` (zod, see `living-city.test.ts`) and
   `cd apps/api && uv run pytest tests/unit/test_template_schema.py` (pydantic) — the API validates again on publish.
4. Preview on `/play/demo?template=<file or id>` and capture a screenshot at the default isometric camera.
5. For realistic worlds (villages, cities, nature, creatures, vehicles), set `fx.material: "polished"` and use authored headless-Blender GLB models from `apps/web/public/models/` (see the **`blender-3d-models`** skill and `apps/web/src/xr/shapes/model-catalog.ts`). Follow its philosophy (§ 0a): real reference photos, detail in the shader, sharp at every distance. A city template lists its building files per variant (`FULL_BUILDING_MODELS` / `LIVING_CITY_MODELS`) so no procedural box is drawn.
6. Judge the result in the Walk view (`apps/web/scripts/walk-shots.mjs`, checklist `blender-3d-models` § 4b) at least twice, fixing from the shots; a template is not done on a top view alone.

## Default look checklist (the Living City, `/play/demo`)

- [ ] At the first second, before Play: a town with its towers, no empty lawn; clear evening sky.
- [ ] The walk begins on a pavement, the street open in front, the towers at its end; the metro neither overhead nor across. Try four seeds (`engine/viewpoint.ts`).
- [ ] The staff and its notes read against the sky; the music still builds houses to the end of the song.
- [ ] `apps/web/src/templates/default/living-city.json`, the store's file and `director/infrastructure/default_template.json` are the same (tests).
- [ ] Smooth on the owner's phone and computer (`scripts/phone-check.mjs`).

## Store submission review

- No external URLs, no scripts, assets only as recipes or validated GLB under the triangle budget.
- Renders the demo song at ≥ 72 fps on Quest 3 (use `xr-verify`).
- Thumbnail generated; license set.

## Notes build the world

A template's `scenery` is only trees, conifers, bushes, clouds (and a few cars/planes), as in Living City. Houses, monuments, props and creatures are never scenery: each one needs a mapping rule so a note builds it. See the `world-base` skill, section *Adding a template*.
