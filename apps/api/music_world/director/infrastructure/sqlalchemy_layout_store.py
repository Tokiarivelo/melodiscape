"""Stored layouts (`world_layouts`): one row per (scope, template id, plan), replaced on regenerate or edit."""

import json
from datetime import UTC, datetime
from typing import cast

from sqlalchemy import Boolean, DateTime, String, Text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column

from music_world.director.application.ports import StoredLayout
from music_world.director.domain.providers import ProviderId
from music_world.shared.db import Base


class WorldLayoutRow(Base):
    __tablename__ = "world_layouts"

    scope: Mapped[str] = mapped_column(String(80), primary_key=True)
    template_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    plan: Mapped[str] = mapped_column(String(16), primary_key=True)
    inventory_digest: Mapped[str] = mapped_column(String(64))
    layout_json: Mapped[str] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(String(16))
    model: Mapped[str] = mapped_column(String(120))
    prompt_version: Mapped[str] = mapped_column(String(32))
    edited: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SqlAlchemyLayoutStore:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def get(self, scope: str, template_id: str, plan: str) -> StoredLayout | None:
        async with self._sessions() as session:
            row = await session.get(WorldLayoutRow, (scope, template_id, plan))
            if row is None:
                return None
            return StoredLayout(
                scope=row.scope,
                template_id=row.template_id,
                plan=row.plan,
                inventory_digest=row.inventory_digest,
                layout=json.loads(row.layout_json),
                provider=cast(ProviderId, row.provider),
                model=row.model,
                prompt_version=row.prompt_version,
                edited=row.edited,
            )

    async def put(self, layout: StoredLayout) -> None:
        async with self._sessions.begin() as session:
            row = await session.get(WorldLayoutRow, (layout.scope, layout.template_id, layout.plan))
            if row is None:
                row = WorldLayoutRow(scope=layout.scope, template_id=layout.template_id, plan=layout.plan)
                session.add(row)
            row.inventory_digest = layout.inventory_digest
            row.layout_json = json.dumps(layout.layout, separators=(",", ":"))
            row.provider, row.model, row.prompt_version = layout.provider, layout.model, layout.prompt_version
            row.edited = layout.edited
            row.updated_at = datetime.now(UTC)
