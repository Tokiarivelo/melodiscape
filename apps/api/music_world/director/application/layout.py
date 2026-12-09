"""Object layout of a chosen template (I41): inventory, deterministic mock layout and validation of model output.

The user picks the template; the director then writes where each object of its inventory grows and in which order
the notes pick them. Model output is untrusted data: it is validated against `WorldLayout`, and only kinds of the
template's own inventory survive."""

import hashlib
import math
from typing import Any

from pydantic import ValidationError

from music_world.director.application.world_kind import has_town, is_engine_recipe, town_class_of
from music_world.schemas.template import MAX_LAYOUT_STEPS, LayoutStep, WorldLayout

# Theme of the objects that grow on the ground, in the order they appear from the centre of the world outwards.
THEME_ORDER = ("keep", "village", "forest", "crystal", "kelp", "coral", "sand", "wreck")
_THEME_OF: dict[str, str] = {
    "recipe:kelp": "kelp",
    "recipe:seagrass": "kelp",
    "recipe:staghorn_coral": "coral",
    "recipe:brain_coral": "coral",
    "recipe:coral_fan": "coral",
    "recipe:tube_sponge": "coral",
    "recipe:sea_anemone": "coral",
    "recipe:starfish": "sand",
    "recipe:sea_urchin": "sand",
    "recipe:crab": "sand",
    "recipe:seashell": "sand",
    "recipe:shipwreck": "wreck",
    "recipe:castle": "keep",
    "recipe:dragon": "keep",
    "recipe:wizard_tower": "village",
    "recipe:mushroom_house": "village",
    "recipe:giant_mushroom": "forest",
    "recipe:magic_tree": "forest",
    "recipe:glow_flower": "forest",
    "recipe:crystal_cluster": "crystal",
}
_WEIGHT: dict[str, float] = {
    "recipe:shipwreck": 0.0,
    "recipe:castle": 0.0,
    "recipe:dragon": 0.12,
    "recipe:wizard_tower": 0.5,
}
_PATCHES: dict[str, int] = {
    "keep": 1,
    "village": 3,
    "forest": 4,
    "crystal": 3,
    "kelp": 3,
    "coral": 4,
    "sand": 2,
    "wreck": 1,
}
_BUILTIN_ROLE = {
    "building": "building",
    "tree": "flora",
    "conifer": "flora",
    "bush": "flora",
    "car": "vehicle",
    "bicycle": "vehicle",
    "cloud": "sky",
    "airplane": "sky",
    "spike": "landmark",
    "terrain_ridge": "terrain",
}
_GIANTS = {"recipe:whale", "recipe:shark"}
_SWIMMERS = {
    "recipe:dolphin",
    "recipe:manta_ray",
    "recipe:sea_turtle",
    "recipe:jellyfish",
    "recipe:octopus",
    "recipe:seahorse",
    "recipe:clownfish",
    "recipe:fish_school",
    "recipe:pufferfish",
}


def role_of(kind: str, town: bool = False) -> str:
    """What an object is for. In a town (`town`), a recipe of a town class is a building, a garden piece, a monument
    or street furniture of the base, whatever theme it has elsewhere."""
    town_class = town_class_of(kind) if town else None
    if town_class is not None:
        return f"town_{town_class}"
    if kind in _BUILTIN_ROLE:
        return _BUILTIN_ROLE[kind]
    if kind in _THEME_OF:
        return "benthic"
    if kind in _GIANTS:
        return "giant"
    if kind == "recipe:bubble_column":
        return "effect"
    return "swimmer" if kind in _SWIMMERS else "other"


def inventory_of(template: dict[str, Any]) -> list[dict[str, str]]:
    """Every kind the template can put in the world (mappings, scenery, recipes), once each, with its role."""
    kinds: dict[str, None] = {}
    for rule in template.get("mappings", []):
        kinds[rule["spawn"]] = None
    for item in template.get("scenery", []):
        kinds[item["kind"]] = None
    for recipe in template.get("recipes", []):
        if not is_engine_recipe(recipe["name"]):
            kinds[f"recipe:{recipe['name']}"] = None
    town = has_town(template)
    return [{"kind": k, "role": role_of(k, town)} for k in kinds]


_CITY_MIX: dict[str, float] = {
    "building": 3.0,
    "tree": 2.0,
    "conifer": 0.8,
    "bush": 1.4,
    "car": 2.5,
    "bicycle": 0.3,
}


# Town objects by recipe name: how often the notes build them and the district they stand in (spec 17, 3.3).
_TOWN_WEIGHT: dict[str, float] = {
    "village_chapel": 0.4,
    "village_tavern": 0.8,
    "village_windmill": 0.6,
    "castle": 0.0,
    "wizard_tower": 0.5,
}
_CLASS_WEIGHT: dict[str, float] = {
    "town_building": 3.0,
    "town_garden": 1.5,
    "town_roadside": 0.8,
    "town_monument": 0.3,
}
_CORE = {
    "village_chapel",
    "village_tavern",
    "castle",
    "wizard_tower",
    "haunted_manor",
    "stone_fountain",
    "statue_of_liberty",
    "market_stall",
}
_EDGE = {
    "village_windmill",
    "village_well",
    "picket_fence",
    "rail_fence",
    "stone_wall",
    "village_gate",
    "boxwood_hedge",
    "iron_gate",
    "gothic_tombstone",
}


def _town_district(kind: str, role: str) -> str | None:
    name = kind.removeprefix("recipe:")
    if name in _CORE:
        return "core"
    if name in _EDGE:
        return "edge"
    return None  # houses, gardens and street furniture stand in every district


def _jitter(audio_hash: str, plan: str, kind: str) -> float:
    """0.8-1.2: the same template gets a slightly different mix per song and plan, always the same for both."""
    raw = hashlib.sha256(f"{audio_hash}|{plan}|{kind}".encode()).hexdigest()
    return 0.8 + 0.4 * int(raw[:6], 16) / 0xFFFFFF


def _town_sequence(inventory: list[dict[str, str]], audio_hash: str, plan: str) -> list[dict[str, Any]]:
    """The objects a town base places: civic buildings at the centre, farms and fences at the edge, houses and gardens
    everywhere (a step without a district stands in every one); the built-in trees, cars and towers of a literal city
    keep the city mix."""
    steps: list[dict[str, Any]] = []
    for item in inventory:
        kind, role = item["kind"], item["role"]
        if role in _CLASS_WEIGHT:
            base = _TOWN_WEIGHT.get(kind.removeprefix("recipe:"), _CLASS_WEIGHT[role])
            district = _town_district(kind, role)
        elif kind in _CITY_MIX:
            base, district = _CITY_MIX[kind], None
        else:
            continue  # sky, giants, swimmers and landmarks keep their own rules
        weight = round(base * _jitter(audio_hash, plan, kind), 2) if base > 0 else 0.0
        steps.append({"kind": kind, "weight": weight, "district": district})
    return steps if any(s["weight"] > 0 for s in steps) else []


def mock_layout(template: dict[str, Any], audio_hash: str = "", kind: str = "", plan: str = "") -> dict[str, Any]:
    """Deterministic layout from the inventory, per song, template and plan.

    Reef and realm: one patch set per theme, from the centre outwards, centre first. Town and city: no patches (the
    base plan lays out streets, lots and gardens); the sequence is the mix of objects the notes become, each town
    object in the district it belongs to."""
    inventory = inventory_of(template)
    grounded = [i["kind"] for i in inventory if i["role"] == "benthic"]
    if kind in ("town", "city") or not grounded:
        return {"inventory": inventory, "patches": [], "sequence": _town_sequence(inventory, audio_hash, plan)}
    themes = [t for t in THEME_ORDER if any(_THEME_OF[k] == t for k in grounded)]
    offset = int(hashlib.sha256(audio_hash.encode()).hexdigest()[:6], 16) / 0xFFFFFF * 2 * math.pi
    wanted = [(t, i) for t in themes for i in range(_PATCHES[t])]
    patches: list[dict[str, Any]] = []
    steps: list[dict[str, Any]] = []
    ids: dict[tuple[str, int], str] = {}
    for n, (theme, i) in enumerate(wanted):
        angle = offset + n * 2.399963
        dist = 0.18 + 0.62 * math.sqrt((n + 0.5) / (len(wanted) + 1))
        pid = f"{theme}_{i + 1}"
        ids[(theme, i)] = pid
        patches.append(
            {
                "id": pid,
                "theme": theme,
                "radius": 0.2 if theme == "wreck" else 0.22,
                "x": round(math.cos(angle) * dist, 3),
                "z": round(math.sin(angle) * dist, 3),
            }
        )
    for theme in themes:
        mine = [k for k in grounded if _THEME_OF[k] == theme]
        for i in range(_PATCHES[theme]):
            for kind in mine:
                steps.append({"kind": kind, "patch": ids[(theme, i)], "weight": _WEIGHT.get(kind, 1.0)})
    return {
        "inventory": inventory,
        "patches": patches[:24],
        "sequence": [s for s in steps if s["patch"] in {p["id"] for p in patches[:24]}][:48],
    }


MAX_WEIGHT = 10.0


def complete_layout(
    layout: WorldLayout, template: dict[str, Any], audio_hash: str = "", kind: str = "", plan: str = ""
) -> WorldLayout:
    """A believable mix whatever the model wrote: the same step (kind, patch, district) listed twice is merged, weights
    are rounded to 0.01 within 0-10, a town landmark without a district gets the mock's, and every object the realistic
    mock would place but the layout forgot is added with the mock's step (a forgotten object never appears). Pure and
    idempotent. Not for an owner's edit, which comes back as saved."""
    mock = mock_layout(template, audio_hash, kind, plan)["sequence"]
    # A town landmark the model left in "every district" stands where it belongs (chapel at the centre, windmill out).
    landmark = {m["kind"]: m["district"] for m in mock if m.get("district") and m.get("patch") is None}
    merged: dict[tuple[str, str | None, str | None], float] = {}
    for step in layout.sequence:
        district = step.district if step.district or step.patch else landmark.get(step.kind)
        key = (step.kind, step.patch, district)
        merged[key] = merged.get(key, 0.0) + step.weight
    present = {k for k, _, _ in merged}
    patch_ids = {p.id for p in layout.patches}
    for extra in mock:
        if extra["kind"] in present:
            continue
        patch = extra.get("patch") if extra.get("patch") in patch_ids else None
        key = (extra["kind"], patch, extra.get("district"))
        merged[key] = merged.get(key, 0.0) + float(extra["weight"])
    sequence = [
        LayoutStep.model_validate({"kind": k, "patch": p, "district": d, "weight": round(min(MAX_WEIGHT, w), 2)})
        for (k, p, d), w in merged.items()
    ][:MAX_LAYOUT_STEPS]
    return layout.model_copy(update={"sequence": sequence})


def parse_layout(raw: dict[str, Any], template: dict[str, Any]) -> WorldLayout | None:
    """A model's layout, if valid: the inventory is always the template's own, steps keep known kinds only."""
    inventory = inventory_of(template)
    known = {i["kind"] for i in inventory}
    try:
        layout = WorldLayout.model_validate({**raw, "inventory": inventory})
    except ValidationError:
        return None
    steps = [s for s in layout.sequence if s.kind in known]
    if not steps or (any(s.patch is not None for s in steps) and not layout.patches):
        return None
    recipes = {f"recipe:{r.get('name')}" for r in template.get("recipes", [])}
    placed = [o for o in layout.placed if not o.kind.startswith("recipe:") or o.kind in recipes]
    return layout.model_copy(update={"sequence": steps, "placed": placed})
