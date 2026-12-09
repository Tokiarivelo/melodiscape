"""Forge collection use cases (spec 18 task 9.2): save, list newest first, bounded per user, owner-only delete."""

from datetime import UTC, datetime, timedelta
from itertools import count

import pytest

from music_world.forge.application.use_cases.collection import DeleteForgedObject, ListForgedObjects, SaveForgedObject
from music_world.forge.domain.errors import CollectionFullError
from music_world.forge.infrastructure.collection_store import InMemoryForgedObjectRepository
from music_world.schemas.forge import ForgedObjectCreate
from music_world.shared.errors import NotFoundError

BODY = ForgedObjectCreate(object_id="lighthouse", family="build", title="A Light", song_title="Neon Nocturne")


def _save(repo: InMemoryForgedObjectRepository, max_per_user: int = 3) -> SaveForgedObject:
    ids = count(1)
    start = datetime(2026, 12, 9, tzinfo=UTC)
    ticks = count()
    return SaveForgedObject(
        repo, lambda: f"id-{next(ids)}", lambda: start + timedelta(seconds=next(ticks)), max_per_user=max_per_user
    )


async def test_save_then_list_newest_first_per_owner() -> None:
    repo = InMemoryForgedObjectRepository()
    save = _save(repo)
    first = await save.execute("ada", BODY)
    second = await save.execute("ada", BODY.model_copy(update={"object_id": "cottage", "title": "A House"}))
    await save.execute("bob", BODY)
    listed = await ListForgedObjects(repo, max_per_user=3).execute("ada")
    assert [o.id for o in listed.items] == [second.id, first.id]
    assert listed.items[0].object_id == "cottage" and listed.limit == 3
    assert first.created_at.startswith("2026-12-09T00:00:00")


async def test_collection_is_bounded() -> None:
    repo = InMemoryForgedObjectRepository()
    save = _save(repo, max_per_user=2)
    await save.execute("ada", BODY)
    await save.execute("ada", BODY)
    with pytest.raises(CollectionFullError):
        await save.execute("ada", BODY)
    await save.execute("bob", BODY)  # another user's bound is separate


async def test_delete_is_owner_only() -> None:
    repo = InMemoryForgedObjectRepository()
    kept = await _save(repo).execute("ada", BODY)
    delete = DeleteForgedObject(repo)
    with pytest.raises(NotFoundError):
        await delete.execute("bob", kept.id)
    await delete.execute("ada", kept.id)
    with pytest.raises(NotFoundError):
        await delete.execute("ada", kept.id)
    assert (await ListForgedObjects(repo).execute("ada")).items == []
