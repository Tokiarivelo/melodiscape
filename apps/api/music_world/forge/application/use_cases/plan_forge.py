"""Plan what a song makes in the forge (spec 18 tasks 5.1, 7.2).

Order: cache → model (Muse) under a daily spend cap → deterministic mood mock. The model only chooses among closed
options; its reply is validated and any failure falls back to the mock, so the forge never breaks.
"""

from collections import OrderedDict
from collections.abc import Callable
from datetime import UTC, datetime
from typing import cast

import structlog
from pydantic import ValidationError

from music_world.forge.application.ports import ForgePlanner
from music_world.forge.application.prompt import FORGE_PROMPT_VERSION, plan_schema, system_prompt, user_prompt
from music_world.forge.domain.errors import ForgePlannerError
from music_world.forge.domain.plan import OBJECTS, choose_forge_plan, seed_of
from music_world.schemas.forge import ForgeFamily, ForgePlan, ForgePlanRequest

log = structlog.get_logger(__name__)

CACHE_SIZE = 512
FAMILY_OF: dict[str, ForgeFamily] = {i: cast(ForgeFamily, fam) for fam, objs in OBJECTS.items() for i in objs}


def _utc_now() -> datetime:
    return datetime.now(UTC)


class PlanForge:
    def __init__(
        self,
        planner: ForgePlanner | None = None,
        *,
        spend_cap_usd_per_day: float = 1.0,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._planner, self._cap, self._clock = planner, spend_cap_usd_per_day, clock
        self._cache: OrderedDict[str, ForgePlan] = OrderedDict()
        self._day, self._spent = "", 0.0

    def spent_today(self) -> float:
        day = self._clock().date().isoformat()
        if day != self._day:
            self._day, self._spent = day, 0.0
        return self._spent

    async def execute(self, cmd: ForgePlanRequest) -> ForgePlan:
        mock = choose_forge_plan(cmd.song, cmd.family)
        if self._planner is None:
            return mock
        key = f"{self._planner.model}|{FORGE_PROMPT_VERSION}|{cmd.family}|{user_prompt(cmd.song)}"
        if (hit := self._cache.get(key)) is not None:
            self._cache.move_to_end(key)
            return hit
        if self.spent_today() >= self._cap:
            log.info("forge.spend_cap_reached")
            return mock
        try:
            reply = await self._planner.propose(
                system_prompt(cmd.family), user_prompt(cmd.song), plan_schema(cmd.family)
            )
            self._spent += reply.cost_usd
            plan = self._validate(reply.data, cmd, mock)
        except ForgePlannerError as exc:
            self._spent += exc.cost_usd
            log.info("forge.planner_fallback", reason=exc.reason)
            return mock
        self._cache[key] = plan
        if len(self._cache) > CACHE_SIZE:
            self._cache.popitem(last=False)
        return plan

    def _validate(self, data: dict[str, object], cmd: ForgePlanRequest, mock: ForgePlan) -> ForgePlan:
        object_id = data.get("objectId")
        family = FAMILY_OF.get(str(object_id))
        if family is None or cmd.family not in ("any", family):
            raise ForgePlannerError("INVALID_OBJECT")
        try:
            return ForgePlan.model_validate(
                {
                    "objectId": object_id,
                    "family": family,
                    "rim": data.get("rim"),
                    "blockMaterial": data.get("blockMaterial"),
                    "title": str(data.get("title", "")).strip()[:40] or mock.title,
                    "seed": seed_of(cmd.song, family),
                    "provider": "muse",
                    "model": self._planner.model if self._planner else mock.model,
                }
            )
        except ValidationError as exc:
            raise ForgePlannerError("INVALID_PLAN") from exc
