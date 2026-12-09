"""Stored layouts per (song, template, plan): get or generate, regenerate, seed, owner edits (spec 17)."""

import json
from pathlib import Path
from typing import Any

import pytest

from music_world.director.application.use_cases.direct_layout import DirectLayout, layout_target
from music_world.director.domain.errors import LayoutInvalidError, LayoutNotOwnedError
from music_world.director.infrastructure.providers.mock import MockProvider
from music_world.schemas.analysis import AnalysisResult
from music_world.schemas.template import WorldLayout
from tests.fakes import InMemoryLayoutStore
from tests.unit.director.helpers import FakeProvider, MemorySpend, small_analysis

FEATURED = Path(__file__).parents[3] / "music_world/templates/infrastructure/featured"


def _template(name: str) -> dict[str, Any]:
    template: dict[str, Any] = json.loads((FEATURED / f"{name}.json").read_text())
    return template


class _Analyses:
    def __init__(self, analysis: AnalysisResult) -> None:
        self.analysis = analysis

    async def execute(self, project_id: str) -> AnalysisResult:
        return self.analysis


class _Owners:
    async def owner_of(self, project_id: str) -> str | None:
        return "u1" if project_id == "p1" else None


def _city_reply() -> dict[str, Any]:
    return {"patches": [], "sequence": [{"kind": "building", "weight": 3, "district": "core"}, {"kind": "tree"}]}


def _director(muse: FakeProvider, store: InMemoryLayoutStore, spent: float = 0.0, cap: float = 10.0) -> DirectLayout:
    return DirectLayout(
        _Analyses(small_analysis()),
        {"muse": muse, "mock": MockProvider()},
        MemorySpend(spent),
        store,
        _Owners(),
        default_provider="muse",
        spend_cap_usd=cap,
    )


async def test_first_call_asks_the_model_and_stores_then_the_second_is_read_back() -> None:
    muse, store = FakeProvider("muse", [_city_reply()]), InMemoryLayoutStore()
    director = _director(muse, store)
    first = await director.execute("p1", _template("living-city"), None, "citadel")
    second = await director.execute("p1", _template("living-city"), None, "citadel")
    assert first.provider == "muse" and not first.stored and first.layout.seed is not None
    assert second.stored and second.layout == first.layout and len(muse.requests) == 1
    assert store.puts == 1 and ("project:p1", "living-city", "citadel") in store.layouts


async def test_another_plan_is_another_layout_and_regenerate_replaces_it() -> None:
    muse = FakeProvider("muse", [_city_reply(), _city_reply(), {"sequence": [{"kind": "car", "weight": 2}]}])
    store = InMemoryLayoutStore()
    director = _director(muse, store)
    ring = await director.execute("p1", _template("living-city"), None, "ring")
    citadel = await director.execute("p1", _template("living-city"), None, "citadel")
    assert ring.layout.seed != citadel.layout.seed and len(muse.requests) == 2
    again = await director.execute("p1", _template("living-city"), None, "ring", regenerate=True)
    kinds = [s.kind for s in again.layout.sequence]
    assert not again.stored and kinds[0] == "car" and again.layout.sequence[0].weight == 2
    assert "tree" in kinds  # the objects the reply forgot are added from the mock
    assert again.layout.seed == ring.layout.seed  # same combination, same world seed


async def test_a_reef_ignores_the_plan() -> None:
    reef = _template("nemo-reef")
    assert layout_target(reef, "citadel").plan == "" and layout_target(_template("rustic-village"), None).plan
    muse, store = FakeProvider("muse", [{"patches": [], "sequence": []}]), InMemoryLayoutStore()
    director = _director(muse, store)
    await director.execute("p1", reef, None, "ring")
    other = await director.execute("p1", reef, None, "citadel")
    # Invalid reply: the mock wrote it; the stored mock layout is offered to the model again, then read back.
    assert other.stored and other.provider == "mock" and len(muse.requests) == 2 and store.puts == 1


async def test_a_stored_mock_layout_is_offered_to_the_model_again() -> None:
    store = InMemoryLayoutStore()
    over_cap = _director(FakeProvider("muse", []), store, spent=11.0)
    mocked = await over_cap.execute("p1", _template("living-city"), None, "ring")
    assert mocked.provider == "mock" and [f.reason for f in mocked.fallbacks] == ["SPEND_CAP"]
    still = await over_cap.execute("p1", _template("living-city"), None, "ring")
    assert still.provider == "mock" and still.stored and store.puts == 1
    muse = FakeProvider("muse", [_city_reply()])
    real = await _director(muse, store).execute("p1", _template("living-city"), None, "ring")
    assert real.provider == "muse" and store.puts == 2


async def test_an_edited_template_gets_a_new_layout() -> None:
    muse, store = FakeProvider("muse", [_city_reply(), _city_reply()]), InMemoryLayoutStore()
    director = _director(muse, store)
    template = _template("living-city")
    await director.execute("p1", template, None, "ring")
    known = {i["kind"] for i in layout_target(template, None).inventory}
    extra = next(k for k in ("spike", "airplane", "bicycle", "terrain_ridge") if k not in known)
    changed = {**template, "scenery": [*template.get("scenery", []), {"kind": extra, "count": 3}]}
    fresh = await director.execute("p1", changed, None, "ring")
    assert not fresh.stored and len(muse.requests) == 2


async def test_the_owner_saves_an_edit_kept_until_a_regenerate() -> None:
    muse, store = FakeProvider("muse", [_city_reply(), _city_reply()]), InMemoryLayoutStore()
    director = _director(muse, store)
    first = await director.execute("p1", _template("living-city"), None, "ring")
    edit = WorldLayout.model_validate({"sequence": [{"kind": "tree", "weight": 4}]})
    saved = await director.save("p1", "u1", _template("living-city"), "ring", edit)
    assert saved.edited and saved.layout.seed == first.layout.seed
    read = await director.execute("p1", _template("living-city"), None, "ring")
    assert read.edited and read.stored and [s.kind for s in read.layout.sequence] == ["tree"]
    with pytest.raises(LayoutNotOwnedError):
        await director.save("p1", "intruder", _template("living-city"), "ring", edit)
    with pytest.raises(LayoutInvalidError):
        bad = WorldLayout.model_validate({"sequence": [{"kind": "recipe:kraken"}]})
        await director.save("p1", "u1", _template("living-city"), "ring", bad)
    again = await director.execute("p1", _template("living-city"), None, "ring", regenerate=True)
    assert not again.edited and again.provider == "muse"
