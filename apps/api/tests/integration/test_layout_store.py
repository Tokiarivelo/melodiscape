"""`SqlAlchemyLayoutStore`: one row per (scope, template id, plan), replaced in place."""

from collections.abc import AsyncIterator

import pytest

from music_world.director.application.ports import StoredLayout
from music_world.director.infrastructure.sqlalchemy_layout_store import SqlAlchemyLayoutStore
from music_world.shared.db import Base, create_engine, create_session_factory


@pytest.fixture
async def store() -> AsyncIterator[SqlAlchemyLayoutStore]:
    engine = create_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield SqlAlchemyLayoutStore(create_session_factory(engine))
    await engine.dispose()


def _layout(plan: str, weight: float, edited: bool = False) -> StoredLayout:
    layout = {"patches": [], "sequence": [{"kind": "building", "weight": weight}], "seed": 7}
    return StoredLayout("project:p1", "living-city", plan, "d" * 64, layout, "muse", "m", "layout-v3", edited)


async def test_round_trip_per_plan_and_replace(store: SqlAlchemyLayoutStore) -> None:
    assert await store.get("project:p1", "living-city", "ring") is None
    await store.put(_layout("ring", 1))
    await store.put(_layout("citadel", 2))
    ring = await store.get("project:p1", "living-city", "ring")
    assert ring is not None and ring.layout["sequence"][0]["weight"] == 1 and ring.provider == "muse"
    await store.put(_layout("ring", 3, edited=True))
    again = await store.get("project:p1", "living-city", "ring")
    assert again is not None and again.edited and again.layout["sequence"][0]["weight"] == 3
    citadel = await store.get("project:p1", "living-city", "citadel")
    assert citadel is not None and citadel.layout["sequence"][0]["weight"] == 2
