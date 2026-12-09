"""Forge collection use cases (spec 18 task 9.2): save, list and delete the signed-in user's kept objects."""

from collections.abc import Callable
from datetime import datetime

from music_world.forge.application.ports import ForgedObjectRepository
from music_world.forge.domain.collection import MAX_PER_USER, ForgedObjectRecord
from music_world.forge.domain.errors import CollectionFullError
from music_world.schemas.forge import ForgedObject, ForgedObjectCreate, ForgedObjectList
from music_world.shared.errors import NotFoundError


def to_contract(record: ForgedObjectRecord) -> ForgedObject:
    return ForgedObject(
        id=record.id,
        object_id=record.object_id,  # type: ignore[arg-type]  # stored from a validated ForgeObjectId
        family=record.family,  # type: ignore[arg-type]
        title=record.title,
        rim=record.rim,
        block_material=record.block_material,  # type: ignore[arg-type]
        seed=record.seed,
        song_id=record.song_id,
        song_title=record.song_title,
        created_at=record.created_at.isoformat(),
    )


class SaveForgedObject:
    def __init__(
        self,
        repo: ForgedObjectRepository,
        new_id: Callable[[], str],
        now: Callable[[], datetime],
        max_per_user: int = MAX_PER_USER,
    ) -> None:
        self._repo, self._new_id, self._now, self._max = repo, new_id, now, max_per_user

    async def execute(self, owner_id: str, body: ForgedObjectCreate) -> ForgedObject:
        if await self._repo.count_for(owner_id) >= self._max:
            raise CollectionFullError(f"your collection holds {self._max} objects, delete one first")
        record = ForgedObjectRecord(
            id=self._new_id(),
            owner_id=owner_id,
            object_id=body.object_id,
            family=body.family,
            title=body.title,
            rim=body.rim,
            block_material=body.block_material,
            seed=body.seed,
            song_id=body.song_id,
            song_title=body.song_title,
            created_at=self._now(),
        )
        await self._repo.add(record)
        return to_contract(record)


class ListForgedObjects:
    def __init__(self, repo: ForgedObjectRepository, max_per_user: int = MAX_PER_USER) -> None:
        self._repo, self._max = repo, max_per_user

    async def execute(self, owner_id: str) -> ForgedObjectList:
        records = await self._repo.list_for(owner_id, self._max)
        return ForgedObjectList(items=[to_contract(r) for r in records], limit=self._max)


class DeleteForgedObject:
    def __init__(self, repo: ForgedObjectRepository) -> None:
        self._repo = repo

    async def execute(self, owner_id: str, record_id: str) -> None:
        if not await self._repo.delete(owner_id, record_id):
            raise NotFoundError("no such object in your collection")
