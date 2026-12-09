"""The kind of world a template builds, as the web engine decides it (`engine/town.ts`, `engine/world-plan.ts`).

The layout director needs it to know what it lays out: patches for a reef or a realm, the order and the districts of
the objects of a town or a city. `TOWN_RECIPE_CLASS` mirrors `engine/town.ts` (a test parses that file)."""

from typing import Any, Literal

WorldKind = Literal["city", "town", "reef", "realm", "open"]
TownClass = Literal["building", "garden", "monument", "roadside"]

# The plate template keeps its own zones: its buildings stand on the plate, not on a town base.
PLATE_TEMPLATE_ID = "neon-nocturne"

TOWN_RECIPE_CLASS: dict[str, TownClass] = {
    "village_cottage": "building",
    "village_tavern": "building",
    "village_chapel": "building",
    "village_windmill": "building",
    "village_well": "garden",
    "park_bench": "roadside",
    "market_stall": "garden",
    "flower_planter": "roadside",
    "stone_fountain": "monument",
    "statue_of_liberty": "monument",
    "picket_fence": "garden",
    "village_gate": "garden",
    "rail_fence": "garden",
    "stone_wall": "garden",
    "boxwood_hedge": "garden",
    "haunted_manor": "building",
    "spooky_tree": "garden",
    "jack_o_lantern": "garden",
    "gothic_tombstone": "garden",
    "witch_cauldron": "garden",
    "candle_cluster": "garden",
    "iron_gate": "garden",
    "castle": "building",
    "wizard_tower": "building",
    "mushroom_house": "building",
    "giant_mushroom": "garden",
    "magic_tree": "garden",
    "glow_flower": "garden",
    "crystal_cluster": "monument",
    "billboard": "roadside",
    "road_sign": "roadside",
    "street_sign": "roadside",
    "led_screen": "roadside",
    "hologram": "roadside",
    "ad_column": "roadside",
}

# Recipes that restyle shapes the city draws itself (`isEngineRecipeName`): not objects the notes spawn.
_ENGINE_RECIPES = frozenset(
    {
        "site_scaffold",
        "site_crane",
        "signal_pole",
        "train",
        "cabin",
        "rail_tie",
        "bridge_lamp",
        "bridge_tower",
        "bridge_deck",
    }
)


def is_engine_recipe(name: str) -> bool:
    return name in _ENGINE_RECIPES or name.startswith("building_")


def town_class_of(kind: str) -> TownClass | None:
    return TOWN_RECIPE_CLASS.get(kind.removeprefix("recipe:")) if kind.startswith("recipe:") else None


def _kinds(template: dict[str, Any]) -> list[str]:
    return [
        *(m["spawn"] for m in template.get("mappings", [])),
        *(s["kind"] for s in template.get("scenery", [])),
        *(f"recipe:{r['name']}" for r in template.get("recipes", [])),
    ]


def is_city(template: dict[str, Any]) -> bool:
    """A literal city: a rule makes `building` (not the plate template)."""
    if template.get("id") == PLATE_TEMPLATE_ID:
        return False
    return any(m["spawn"] == "building" for m in template.get("mappings", []))


def has_town(template: dict[str, Any]) -> bool:
    """The template stands on the town base: a literal city, or buildings of its own."""
    return is_city(template) or any(town_class_of(k) == "building" for k in _kinds(template))


def world_kind(template: dict[str, Any], grounded: bool) -> WorldKind:
    """`grounded`: the template has objects that grow in patches on the ground (role `benthic`)."""
    if is_city(template):
        return "city"
    if has_town(template):
        return "town"
    if not grounded:
        return "open"
    environment = (template.get("fx") or {}).get("environment", "land")
    return "reef" if environment == "underwater" else "realm"


def uses_plan(kind: WorldKind) -> bool:
    """Only a town or a city stands on a base plan: other worlds ignore it (requirement 1.2)."""
    return kind in ("city", "town")
