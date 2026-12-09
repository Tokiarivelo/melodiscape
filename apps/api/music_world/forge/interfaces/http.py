from typing import Annotated

from fastapi import APIRouter, Depends, Request

from music_world.forge.application.use_cases.plan_forge import PlanForge
from music_world.schemas.forge import ForgePlan, ForgePlanRequest
from music_world.shared.auth import CurrentCaller
from music_world.shared.errors import RateLimitedError
from music_world.shared.http import ERROR_RESPONSES
from music_world.shared.rate_limit import RateLimiter

router = APIRouter(prefix="/api/forge", tags=["forge"])


async def _plan_forge(request: Request, caller: CurrentCaller) -> PlanForge:
    forge = request.app.state.container.forge
    limiter: RateLimiter = forge.limiter
    if not await limiter.allow(caller.rate_key):
        raise RateLimitedError("too many forge plans, try again later")
    use_case: PlanForge = forge.plan_forge
    return use_case


@router.post(
    "/plan",
    response_model=ForgePlan,
    response_model_by_alias=True,
    summary="Choose the object a song makes in the forge and its look (Muse when configured, else the mood mock)",
    responses={422: ERROR_RESPONSES[422], 429: ERROR_RESPONSES[429]},
)
async def plan(body: ForgePlanRequest, use_case: Annotated[PlanForge, Depends(_plan_forge)]) -> ForgePlan:
    return await use_case.execute(body)
