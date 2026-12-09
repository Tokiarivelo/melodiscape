"""World kind and town classes of the layout director mirror the web engine (`engine/town.ts`)."""

import json
import re
from pathlib import Path

from music_world.director.application.layout import inventory_of
from music_world.director.application.world_kind import TOWN_RECIPE_CLASS, uses_plan, world_kind

ROOT = Path(__file__).parents[5]
FEATURED = ROOT / "apps/api/music_world/templates/infrastructure/featured"


def _kind(name: str) -> str:
    template = json.loads((FEATURED / f"{name}.json").read_text())
    grounded = any(i["role"] == "benthic" for i in inventory_of(template))
    return world_kind(template, grounded)


def test_town_recipe_classes_equal_the_web_engine() -> None:
    source = (ROOT / "apps/web/src/engine/town.ts").read_text()
    block = source.split("export const TOWN_RECIPE_CLASS", 1)[1].split("};", 1)[0]
    web = dict(re.findall(r"^\s*(\w+): '(\w+)',", block, re.MULTILINE))
    assert web == TOWN_RECIPE_CLASS


def test_world_kinds_of_the_featured_templates() -> None:
    assert _kind("living-city") == "city"
    assert _kind("rustic-village") == "town"
    assert _kind("enchanted-realm") == "town"
    assert _kind("nemo-reef") == "reef"
    assert uses_plan("town") and uses_plan("city") and not uses_plan("reef") and not uses_plan("open")
