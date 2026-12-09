"""Ports of the forge context (implemented in infrastructure/)."""

from dataclasses import dataclass
from typing import Any, Protocol

from music_world.forge.domain.collection import ForgedObjectRecord


@dataclass(frozen=True)
class PlannerReply:
    data: dict[str, Any]  # parsed JSON object, not validated
    cost_usd: float = 0.0


class ForgePlanner(Protocol):
    """A model that proposes a forge plan. Returns parsed JSON or raises `ForgePlannerError`; never logs prompts."""

    @property
    def model(self) -> str: ...

    async def propose(self, system: str, user: str, schema: dict[str, Any]) -> PlannerReply: ...


class ForgedObjectRepository(Protocol):
    """The users' kept forge objects (`forged_objects`)."""

    async def add(self, record: ForgedObjectRecord) -> None: ...

    async def count_for(self, owner_id: str) -> int: ...

    async def list_for(self, owner_id: str, limit: int) -> list[ForgedObjectRecord]: ...

    async def delete(self, owner_id: str, record_id: str) -> bool:
        """Delete the owner's record; False when it does not exist or belongs to someone else."""
        ...
