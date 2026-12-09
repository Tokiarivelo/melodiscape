"""Ports of the forge context (implemented in infrastructure/)."""

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class PlannerReply:
    data: dict[str, Any]  # parsed JSON object, not validated
    cost_usd: float = 0.0


class ForgePlanner(Protocol):
    """A model that proposes a forge plan. Returns parsed JSON or raises `ForgePlannerError`; never logs prompts."""

    @property
    def model(self) -> str: ...

    async def propose(self, system: str, user: str, schema: dict[str, Any]) -> PlannerReply: ...
