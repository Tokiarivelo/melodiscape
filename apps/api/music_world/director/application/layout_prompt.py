"""Layout prompt: analysis summary + the chosen template's inventory, world kind and base plan → one `WorldLayout`."""

import json
from typing import Any

from music_world.director.application.summary import AnalysisSummary

LAYOUT_PROMPT_VERSION = "layout-v4"  # bump on any change of the text below

_ROLE = """You are the set designer of Melodiscape. The user chose a world template and a base plan; the inventory
lists every object the template can put in the world, with its role. Write the layout: where each object stands and in
which order the notes pick them, as a real place would be built.

Rules:
- Answer with exactly one JSON object: {"patches": [...], "sequence": [...]}. No prose, no Markdown.
- sequence: ordered steps {"kind": <a kind of the inventory>, "patch": <a patch id or null>, "weight": 0-10,
  "district": "core" | "mid" | "edge" | null}. Notes walk through the sequence in order, each step in proportion to
  its weight; weight 0 keeps a rare landmark out of the rotation. Use only kinds of the inventory. At most 48 steps.
- Every object of the inventory that this world kind places gets at least one step: a world of one object looks
  empty. One step per object and patch (and district): never list the same one twice. Weights with one decimal.

World kind "reef" or "realm" (objects with role "benthic" grow in patches on the ground):
- patches: regions in normalized coordinates -1..1, each {"id": "keep_1" (lowercase, digits, underscore),
  "theme": kelp | coral | sand | wreck | keep | village | forest | crystal, "x", "z", "radius" 0.05-0.6}.
  The heart of the world (keep, village) near the centre, the outskirts (forest, crystal, kelp, sand) outwards, a wreck
  alone far out. Patches must not overlap. At most 24 patches. Every benthic object appears in a step with a patch.

World kind "town" or "city" (the base plan lays out streets, lots, gardens and parks):
- "patches": [] and every step has "patch": null.
- Steps are the objects the plan places: roles town_building, town_garden, town_monument, town_roadside, and the
  built-ins building, tree, conifer, bush, car, bicycle. Objects with other roles (sky, giant, swimmer…) keep their own
  rules: leave them out.
- district: where a step's objects stand; null means every district. "core" the centre (civic and tall buildings:
  chapel, tavern, castle, manor, towers, fountains, statues), "mid" the ring of houses, "edge" the outskirts (windmills,
  wells, fences, gates, hedges, farms). Ordinary houses, gardens, trees and street furniture are usually null, so every
  district has houses between its landmarks. A walled plan (districts, citadel, bastion) keeps its keep and
  civic buildings in "core"; a hamlet is mostly "mid" and "edge".
- Weights make a believable mix: many houses, few landmarks (a chapel or a castle gets weight 0.3-1), trees and gardens
  between them, cars in a city.

Let the song decide the mood: calm music gets few, wide, soft patches and a sparse town; dense or loud music gets
crowded patches and a busy town."""

_PLAN_WORDS: dict[str, str] = {
    "ring": "a grid town inside a river ring and mountains",
    "hamlet": "a farm hamlet on a river bend: a few lanes, wide gaps, fields all round",
    "districts": "districts closed by two walls, farms outside, gates where streets cross",
    "citadel": "a citadel: a keep on a hill at the centre, a wall round the town",
    "bastion": "a star-shaped bastion town inside its fortifications",
    "island": "a town on an island in a lake",
    "wheel": "a wheel town: ring roads and spokes round a central square",
    "organic": "an organic town: winding lanes, houses along them",
    "spiral": "a spiral town: one road winds from the centre out, houses along it",
    "coast": "a town on an island in the open sea: beaches, a harbour, a coast road, a green mountain",
}


class LayoutPromptSet:
    version = LAYOUT_PROMPT_VERSION

    def system(self, schema: dict[str, Any]) -> str:
        return f"{_ROLE}\n\nJSON Schema (WorldLayout):\n{json.dumps(schema, separators=(',', ':'))}"

    def user(self, summary: AnalysisSummary, inventory: list[dict[str, str]], kind: str = "", plan: str = "") -> str:
        listed = "\n".join(f"- {i['kind']} ({i['role']})" for i in inventory)
        world = f"World kind: {kind or 'realm'}"
        if plan:
            world += f"\nBase plan: {plan} ({_PLAN_WORDS.get(plan, 'a town base')})"
        return (
            f"Music summary:\n{summary.text()}\n\n{world}\n\nInventory of the template:\n{listed}\n\n"
            "Return one layout JSON object."
        )
