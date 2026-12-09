"""Forge collection stores: SQLAlchemy (`forged_objects`) and an in-memory one for tests and DB-less runs."""

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Uuid, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column

from music_world.forge.domain.collection import ForgedObjectRecord
from music_world.shared.db import Base


class ForgedObjectRow(Base):
    __tablename__ = "forged_objects"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True)
    owner_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), index=True)
    object_id: Mapped[str] = mapped_column(String(40))
    family: Mapped[str] = mapped_column(String(16))
    title: Mapped[str] = mapped_column(String(40))
    rim: Mapped[str] = mapped_column(String(7))
    block_material: Mapped[str] = mapped_column(String(16))
    seed: Mapped[int] = mapped_column(Integer)
    song_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    song_title: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


def _record(row: ForgedObjectRow) -> ForgedObjectRecord:
    return ForgedObjectRecord(
        id=row.id,
        owner_id=row.owner_id,
        object_id=row.object_id,
        family=row.family,
        title=row.title,
        rim=row.rim,
        block_material=row.block_material,
        seed=row.seed,
        song_id=row.song_id,
        song_title=row.song_title,
        created_at=row.created_at,
    )


class SqlAlchemyForgedObjectRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def add(self, record: ForgedObjectRecord) -> None:
        async with self._sessions.begin() as session:
            session.add(ForgedObjectRow(**record.__dict__))

    async def count_for(self, owner_id: str) -> int:
        async with self._sessions() as session:
            query = select(func.count()).select_from(ForgedObjectRow).where(ForgedObjectRow.owner_id == owner_id)
            return int((await session.execute(query)).scalar_one())

    async def list_for(self, owner_id: str, limit: int) -> list[ForgedObjectRecord]:
        async with self._sessions() as session:
            query = (
                select(ForgedObjectRow)
                .where(ForgedObjectRow.owner_id == owner_id)
                .order_by(ForgedObjectRow.created_at.desc(), ForgedObjectRow.id.desc())
                .limit(limit)
            )
            return [_record(row) for row in (await session.execute(query)).scalars()]

    async def delete(self, owner_id: str, record_id: str) -> bool:
        async with self._sessions.begin() as session:
            query = delete(ForgedObjectRow).where(ForgedObjectRow.id == record_id, ForgedObjectRow.owner_id == owner_id)
            result = await session.execute(query)
            return bool(getattr(result, "rowcount", 0))


class InMemoryForgedObjectRepository:
    def __init__(self) -> None:
        self._rows: dict[str, ForgedObjectRecord] = {}

    async def add(self, record: ForgedObjectRecord) -> None:
        self._rows[record.id] = record

    async def count_for(self, owner_id: str) -> int:
        return sum(1 for r in self._rows.values() if r.owner_id == owner_id)

    async def list_for(self, owner_id: str, limit: int) -> list[ForgedObjectRecord]:
        mine = [r for r in self._rows.values() if r.owner_id == owner_id]
        return sorted(mine, key=lambda r: (r.created_at, r.id), reverse=True)[:limit]

    async def delete(self, owner_id: str, record_id: str) -> bool:
        row = self._rows.get(record_id)
        if row is None or row.owner_id != owner_id:
            return False
        del self._rows[record_id]
        return True
