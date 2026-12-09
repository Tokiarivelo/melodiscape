from typing import TYPE_CHECKING, Annotated

from fastapi import APIRouter, Depends, Path, Request, Response

from music_world.forge.application.use_cases.plan_forge import PlanForge
from music_world.schemas.forge import ForgedObject, ForgedObjectCreate, ForgedObjectList, ForgePlan, ForgePlanRequest
from music_world.shared.auth import CurrentCaller, SignedInCaller
from music_world.shared.errors import RateLimitedError
from music_world.shared.http import ERROR_RESPONSES
from music_world.shared.rate_limit import RateLimiter

if TYPE_CHECKING:
    from music_world.shared.container import ForgeCollection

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


def _collection(request: Request) -> "ForgeCollection":
    collection: ForgeCollection = request.app.state.container.forge.collection
    return collection


@router.get(
    "/collection",
    response_model=ForgedObjectList,
    response_model_by_alias=True,
    summary="The signed-in user's kept forge objects, newest first",
    responses={401: ERROR_RESPONSES[401]},
)
async def list_collection(request: Request, caller: SignedInCaller) -> ForgedObjectList:
    assert caller.user_id is not None
    result: ForgedObjectList = await _collection(request).list.execute(caller.user_id)
    return result


@router.post(
    "/collection",
    status_code=201,
    response_model=ForgedObject,
    response_model_by_alias=True,
    summary="Keep a finished forge object in the signed-in user's collection",
    responses={401: ERROR_RESPONSES[401], 409: ERROR_RESPONSES[409], 422: ERROR_RESPONSES[422]},
)
async def save_to_collection(request: Request, body: ForgedObjectCreate, caller: SignedInCaller) -> ForgedObject:
    assert caller.user_id is not None
    result: ForgedObject = await _collection(request).save.execute(caller.user_id, body)
    return result


@router.delete(
    "/collection/{record_id}",
    status_code=204,
    summary="Remove an object from the signed-in user's collection (404 when it is not theirs)",
    responses={401: ERROR_RESPONSES[401], 404: ERROR_RESPONSES[404]},
)
async def delete_from_collection(
    request: Request, record_id: Annotated[str, Path(max_length=64)], caller: SignedInCaller
) -> Response:
    assert caller.user_id is not None
    await _collection(request).delete.execute(caller.user_id, record_id)
    return Response(status_code=204)
