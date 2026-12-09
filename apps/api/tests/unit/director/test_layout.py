"""Object layout of a chosen template (I41): inventory, mock layout, validation of model output."""

import json
from pathlib import Path
from typing import Any

from music_world.director.application.layout import inventory_of, mock_layout, parse_layout, role_of
from music_world.schemas.template import WorldLayout

FEATURED = Path(__file__).parents[3] / "music_world/templates/infrastructure/featured"


def _realm() -> dict[str, Any]:
    return json.loads((FEATURED / "enchanted-realm.json").read_text())


def test_inventory_lists_every_kind_once_with_its_role() -> None:
    inv = inventory_of(_realm())
    kinds = [i["kind"] for i in inv]
    assert len(kinds) == len(set(kinds))
    assert {"kind": "recipe:castle", "role": "town_building"} in inv  # a realm with a castle stands on the town base
    assert {"kind": "recipe:magic_tree", "role": "town_garden"} in inv
    assert role_of("building") == "building" and role_of("recipe:whale") == "giant"
    assert role_of("recipe:castle") == "benthic"  # outside a town, a castle is the keep of a realm


def _reef() -> dict[str, Any]:
    return json.loads((FEATURED / "nemo-reef.json").read_text())


def test_mock_layout_is_valid_deterministic_and_grows_from_the_centre() -> None:
    template = _reef()
    layout = mock_layout(template, "sha256:abc")
    assert layout == mock_layout(template, "sha256:abc")
    parsed = WorldLayout.model_validate(layout)
    assert parsed.patches[0].theme == "kelp"
    assert {s.kind for s in parsed.sequence} >= {"recipe:kelp", "recipe:brain_coral"}
    assert next(s for s in parsed.sequence if s.kind == "recipe:shipwreck").weight == 0


def test_parse_layout_keeps_only_kinds_of_the_template_and_rejects_nonsense() -> None:
    template = _reef()
    raw = {
        "patches": [{"id": "a", "theme": "kelp", "x": 0.2, "z": -0.3, "radius": 0.3}],
        "sequence": [
            {"kind": "recipe:kelp", "patch": "a", "weight": 2},
            {"kind": "recipe:kraken", "patch": "a", "weight": 2},
        ],
    }
    layout = parse_layout(raw, template)
    assert layout is not None and [s.kind for s in layout.sequence] == ["recipe:kelp"]
    assert parse_layout({"patches": [], "sequence": []}, template) is None
    assert parse_layout({**raw, "sequence": [{"kind": "recipe:kelp", "patch": "zz"}]}, template) is None


def test_mock_layout_of_a_town_keeps_its_houses_and_a_city_keeps_its_mix() -> None:
    village = json.loads((FEATURED / "rustic-village.json").read_text())
    assert mock_layout(village, "sha256:abc")["sequence"] == []  # the town's own rules build the houses
    city = json.loads((FEATURED / "living-city.json").read_text())
    kinds = {s["kind"] for s in mock_layout(city, "sha256:abc")["sequence"]}
    assert {"building", "tree"} <= kinds
