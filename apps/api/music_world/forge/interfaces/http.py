from typing import Annotated

from fastapi import APIRouter, Depends

from music_world.forge.application.use_cases.plan_forge import PlanForge
from music_world.schemas.forge import ForgePlan, ForgePlanRequest

router = APIRouter(prefix="/api/forge", tags=["forge"])


def _plan_forge() -> PlanForge:
    return PlanForge()


@router.post(
    "/plan",
    response_model=ForgePlan,
    response_model_by_alias=True,
    summary="Choose the object a song makes in the forge and its look (deterministic, no model call)",
    responses={422: {"description": "Invalid song summary"}},
)
async def plan(body: ForgePlanRequest, use_case: Annotated[PlanForge, Depends(_plan_forge)]) -> ForgePlan:
    return await use_case.execute(body)
