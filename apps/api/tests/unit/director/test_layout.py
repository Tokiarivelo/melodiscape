"""Object layout of a chosen template (I41): inventory, mock layout, validation of model output."""

import json
from pathlib import Path
from typing import Any

from music_world.director.application.layout import complete_layout, inventory_of, mock_layout, parse_layout, role_of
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


def test_mock_layout_of_a_town_puts_civic_buildings_at_the_centre_and_windmills_at_the_edge() -> None:
    village = json.loads((FEATURED / "rustic-village.json").read_text())
    layout = WorldLayout.model_validate(mock_layout(village, "sha256:abc", "town", "ring"))
    steps = {s.kind: s for s in layout.sequence}
    assert layout.patches == [] and all(s.patch is None for s in layout.sequence)
    assert steps["recipe:village_cottage"].district is None  # houses stand in every district
    assert steps["recipe:village_chapel"].district == "core"
    assert steps["recipe:village_windmill"].district == "edge"
    assert steps["recipe:village_cottage"].weight > steps["recipe:village_chapel"].weight
    # The same song and plan give the same mix; another plan nudges the weights.
    assert mock_layout(village, "sha256:abc", "town", "ring") == mock_layout(village, "sha256:abc", "town", "ring")
    assert mock_layout(village, "sha256:abc", "town", "citadel") != mock_layout(village, "sha256:abc", "town", "ring")


def test_mock_layout_of_a_city_keeps_its_mix_and_a_realm_town_keeps_its_landmarks_rare() -> None:
    city = json.loads((FEATURED / "living-city.json").read_text())
    kinds = {s["kind"] for s in mock_layout(city, "sha256:abc", "city", "ring")["sequence"]}
    assert {"building", "tree"} <= kinds
    realm = mock_layout(_realm(), "sha256:abc", "town", "citadel")["sequence"]
    castle = next(s for s in realm if s["kind"] == "recipe:castle")
    assert castle["weight"] == 0 and castle["district"] == "core"


def test_the_layout_prompt_names_the_world_kind_and_the_plan() -> None:
    from music_world.director.application.layout_prompt import LAYOUT_PROMPT_VERSION, LayoutPromptSet
    from music_world.director.application.summary import summarize
    from tests.unit.director.helpers import small_analysis

    text = LayoutPromptSet().user(summarize(small_analysis()), inventory_of(_realm()), "town", "citadel")
    assert "World kind: town" in text and "Base plan: citadel (a citadel" in text
    assert "recipe:castle (town_building)" in text and LAYOUT_PROMPT_VERSION == "layout-v4"


def test_complete_layout_adds_forgotten_objects_merges_twins_and_rounds_weights() -> None:
    """Live Muse replies listed one object of twelve, or the same tree twice with long decimals (2026-12-09)."""
    village = json.loads((FEATURED / "rustic-village.json").read_text())
    reply = {
        "patches": [],
        "sequence": [
            {"kind": "recipe:village_cottage", "patch": None, "weight": 5.077631254158083},
            {"kind": "tree", "patch": None, "weight": 2},
            {"kind": "tree", "patch": None, "weight": 10},
            {"kind": "recipe:village_windmill", "patch": None, "weight": 0.5},
        ],
    }
    parsed = parse_layout(reply, village)
    assert parsed is not None
    done = complete_layout(parsed, village, "sha256:abc", "town", "ring")
    steps = {s.kind: s for s in done.sequence}
    mock = {s["kind"] for s in mock_layout(village, "sha256:abc", "town", "ring")["sequence"]}
    assert mock <= set(steps)  # every object the plan places is in the mix
    assert steps["recipe:village_cottage"].weight == 5.08  # the model's choice kept, rounded
    assert steps["tree"].weight == 10 and len([s for s in done.sequence if s.kind == "tree"]) == 1
    assert steps["recipe:village_chapel"].district == "core"  # added from the mock, in its district
    assert steps["recipe:village_windmill"].district == "edge"  # a landmark the model left anywhere goes out
    assert complete_layout(done, village, "sha256:abc", "town", "ring") == done  # stable


def test_complete_layout_of_a_reef_keeps_the_model_patches() -> None:
    reef = _reef()
    layout = WorldLayout.model_validate(mock_layout(reef, "sha256:abc"))
    partial = layout.model_copy(update={"sequence": layout.sequence[:2]})
    done = complete_layout(partial, reef, "sha256:abc")
    assert {s.kind for s in done.sequence} == {s.kind for s in layout.sequence}
    assert all(s.patch is None or s.patch in {p.id for p in done.patches} for s in done.sequence)


def test_parse_layout_keeps_placed_objects_of_the_template_only() -> None:
    village = json.loads((FEATURED / "rustic-village.json").read_text())
    reply = {
        "patches": [],
        "sequence": [{"kind": "recipe:village_cottage", "weight": 3}],
        "placed": [
            {"id": "o1", "kind": "recipe:village_well", "x": 3, "z": -4},
            {"id": "o2", "kind": "tree", "x": 1, "z": 1},
            {"id": "o3", "kind": "recipe:not_here", "x": 0, "z": 0},
        ],
    }
    parsed = parse_layout(reply, village)
    assert parsed is not None and [o.id for o in parsed.placed] == ["o1", "o2"]
