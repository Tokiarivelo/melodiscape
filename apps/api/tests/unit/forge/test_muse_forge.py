"""18-music-forge task 7.2: Muse forge director with cache, daily spend cap and mock fallback."""

import json
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from music_world.forge.application.ports import PlannerReply
from music_world.forge.application.prompt import plan_schema, system_prompt, user_prompt
from music_world.forge.application.use_cases.plan_forge import PlanForge
from music_world.forge.domain.errors import ForgePlannerError
from music_world.forge.domain.plan import OBJECTS, choose_forge_plan
from music_world.forge.infrastructure.muse_planner import MuseForgePlanner, cost_usd
from music_world.schemas.forge import ForgePlanRequest, SongSummary

SONG = SongSummary.model_validate({"durationSec": 200, "tempoBpm": 128, "minor": False, "energy": 0.7})
GOOD = {"objectId": "lyra-strand", "rim": "#ff8a2a", "blockMaterial": "wood", "title": "Strings of Dawn"}


class FakePlanner:
    def __init__(self, data: Any = GOOD, cost: float = 0.001, error: str | None = None) -> None:
        self.data, self.cost, self.error, self.calls = data, cost, error, 0

    @property
    def model(self) -> str:
        return "muse-ember-1.1"

    async def propose(self, system: str, user: str, schema: dict[str, Any]) -> PlannerReply:
        self.calls += 1
        if self.error:
            raise ForgePlannerError(self.error, cost_usd=self.cost)
        return PlannerReply(self.data, self.cost)


def request(family: str = "any") -> ForgePlanRequest:
    return ForgePlanRequest.model_validate({"song": SONG.model_dump(by_alias=True), "family": family})


async def test_model_plan_is_used_and_cached():
    planner = FakePlanner()
    use_case = PlanForge(planner)
    plan = await use_case.execute(request())
    assert (plan.object_id, plan.family, plan.provider, plan.model) == (
        "lyra-strand",
        "sculpt",
        "muse",
        "muse-ember-1.1",
    )
    assert (await use_case.execute(request())) == plan and planner.calls == 1


@pytest.mark.parametrize(
    "data",
    [
        {**GOOD, "objectId": "someone-famous"},
        {**GOOD, "rim": "red"},
        {**GOOD, "blockMaterial": "gold"},
        {"objectId": "cottage"},
    ],
)
async def test_invalid_reply_falls_back_to_the_mock(data):
    plan = await PlanForge(FakePlanner(data)).execute(request())
    assert plan == choose_forge_plan(SONG) and plan.provider == "mock"


async def test_object_outside_the_asked_family_is_refused():
    plan = await PlanForge(FakePlanner()).execute(request("build"))
    assert plan.provider == "mock" and plan.family == "build"


async def test_errors_and_the_daily_cap_fall_back_and_count_spend():
    day = [datetime(2026, 12, 9, tzinfo=UTC)]
    failing = FakePlanner(error="TIMEOUT", cost=0.6)
    use_case = PlanForge(failing, spend_cap_usd_per_day=1.0, clock=lambda: day[0])
    for tempo in (100, 101, 102):
        song = {**SONG.model_dump(by_alias=True), "tempoBpm": tempo}
        assert (await use_case.execute(ForgePlanRequest.model_validate({"song": song}))).provider == "mock"
    assert failing.calls == 2  # the third call is over the cap
    day[0] = datetime(2026, 12, 10, tzinfo=UTC)
    assert use_case.spent_today() == 0.0


@settings(max_examples=60, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(st.dictionaries(st.sampled_from(["objectId", "rim", "blockMaterial", "title", "x"]), st.text(max_size=50)))
async def test_any_model_reply_gives_a_valid_plan(data):
    plan = await PlanForge(FakePlanner(data)).execute(request())
    assert plan.object_id in OBJECTS[plan.family]


def test_prompt_sends_numbers_only_and_closed_options():
    user = json.loads(user_prompt(SONG))
    assert set(user) == {"durationSec", "tempoBpm", "mode", "energy"}
    assert plan_schema("build")["properties"]["objectId"]["enum"] == ["cottage", "lighthouse", "townhouse"]
    assert "echo-fox" in system_prompt("any")


async def test_muse_adapter_parses_reply_and_cost():
    seen: list[dict[str, Any]] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(json.loads(req.content))
        body = {
            "choices": [{"message": {"content": json.dumps(GOOD)}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 1000, "completion_tokens": 100},
        }
        return httpx.Response(200, json=body)

    planner = MuseForgePlanner("k", "muse-ember-1.1", transport=httpx.MockTransport(handler))
    reply = await planner.propose("s", "u", plan_schema("any"))
    assert reply.data == GOOD and reply.cost_usd == pytest.approx(cost_usd("muse-ember-1.1", 1000, 100))
    assert seen[0]["response_format"]["type"] == "json_schema" and seen[0]["model"] == "muse-ember-1.1"
    await planner.aclose()


async def test_muse_adapter_retries_once_then_raises():
    calls = []

    def handler(req: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503)

    planner = MuseForgePlanner("k", "muse-ember-1.1", transport=httpx.MockTransport(handler), backoff_sec=0)
    with pytest.raises(ForgePlannerError):
        await planner.propose("s", "u", {})
    assert len(calls) == 2
    await planner.aclose()
