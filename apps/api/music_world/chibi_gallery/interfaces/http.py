"""`/api/admin/chibi`: the chibi figurine generations (moderators only: 404 for everyone else).

`/api/chibi/cast`: the characters among them that anyone may play a song with or fight with.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request
from fastapi.responses import FileResponse

from music_world.chibi_gallery.domain.model import Generation
from music_world.schemas.chibi_gallery import (
    ChibiCast,
    ChibiCastMember,
    ChibiGallery,
    ChibiGeneration,
    ChibiImage,
    ChibiMetric,
    ChibiVersion,
    ChibiWearItem,
)
from music_world.shared.auth import require_moderator
from music_world.shared.container import ChibiGalleryServices
from music_world.shared.errors import NotFoundError
from music_world.shared.http import ERROR_RESPONSES

PREFIX = "/api/admin/chibi"
router = APIRouter(prefix=PREFIX, tags=["chibi-gallery"], dependencies=[Depends(require_moderator)])
# Private likenesses: never stored by a shared cache, never sniffed as another type.
_PUBLIC = {"Cache-Control": "public, max-age=3600", "X-Content-Type-Options": "nosniff"}
CAST_PREFIX = "/api/chibi/cast"
cast_router = APIRouter(prefix=CAST_PREFIX, tags=["chibi-cast"])
_PRIVATE = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}


def _services(request: Request) -> ChibiGalleryServices:
    services: ChibiGalleryServices | None = request.app.state.container.chibi_gallery
    if services is None:
        raise NotFoundError("not found")
    return services


Services = Annotated[ChibiGalleryServices, Depends(_services)]
Segment = Annotated[str, Path(min_length=1, max_length=100)]


def _out(g: Generation) -> ChibiGeneration:
    def url(version: str, name: str) -> str:
        return f"{PREFIX}/{g.id}/{version}/{name}"

    return ChibiGeneration(
        id=g.id,
        number=g.number,
        title=g.title,
        date=g.date,
        method=g.method,
        rights=g.rights,
        summary=g.summary,
        files_available=g.files_available,
        versions=[
            ChibiVersion(
                id=v.id,
                label=v.label,
                note=v.note,
                model_url=url(v.id, v.model) if v.model else None,
                yaw=v.yaw,
                images=[ChibiImage(url=url(v.id, i.file), caption=i.caption) for i in v.images],
                metrics=[ChibiMetric(label=m.label, value=m.value) for m in v.metrics],
                wear_url=url(v.id, v.wear) if v.wear else None,
                wear_items=[
                    ChibiWearItem.model_validate({"slot": w.slot, "title": w.title, "title_fr": w.title_fr})
                    for w in v.wear_items
                ],
                detail_url=url(v.id, v.detail) if v.detail else None,
                place_url=url(v.id, v.place) if v.place else None,
                fight_url=url(v.id, v.fight) if v.fight else None,
                moves_url=url(v.id, v.moves) if v.moves else None,
            )
            for v in g.versions
        ],
    )


@router.get(
    "",
    response_model=ChibiGallery,
    summary="Every chibi generation, oldest first (moderators only; 404 otherwise)",
    responses={404: ERROR_RESPONSES[404]},
)
async def list_generations(services: Services) -> ChibiGallery:
    generations = await services.list_generations.execute()
    return ChibiGallery(generations=[_out(g) for g in generations])


@router.get(
    "/{generation}/{version}/{name}",
    response_class=FileResponse,
    summary="A model or image a generation's manifest lists (moderators only; 404 otherwise)",
    responses={404: ERROR_RESPONSES[404]},
)
async def get_file(generation: Segment, version: Segment, name: Segment, services: Services) -> FileResponse:
    found = await services.get_file.execute(generation, version, name)
    return FileResponse(found.path, media_type=found.media_type, headers=_PRIVATE)


def _member(g: Generation) -> ChibiCastMember | None:
    version = g.cast_version
    if g.cast is None or version is None or version.model is None:
        return None
    whole = not g.cast.duel_only

    def url(name: str | None) -> str | None:
        return f"{CAST_PREFIX}/{g.id}/{name}" if name else None

    return ChibiCastMember(
        id=g.id,
        title=g.cast.name or g.title,
        model_url=url(version.model) if whole else None,
        yaw=version.yaw,
        detail_url=url(version.detail) if whole else None,
        place_url=url(version.place),
        fight_url=url(version.fight),
        moves_url=url(version.moves),
        portrait_url=url(g.cast.portrait),
    )


@cast_router.get(
    "", response_model=ChibiCast, summary="The characters a song can make and those of the duel, oldest first (public)"
)
async def list_cast(services: Services) -> ChibiCast:
    members = [_member(g) for g in await services.list_cast.execute()]
    return ChibiCast(members=[m for m in members if m])


@cast_router.get(
    "/{generation}/{name}",
    response_class=FileResponse,
    summary="The model, detail, place, fight version or portrait of a character of the cast (public)",
    responses={404: ERROR_RESPONSES[404]},
)
async def get_cast_file(generation: Segment, name: Segment, services: Services) -> FileResponse:
    found = await services.get_cast_file.execute(generation, name)
    return FileResponse(found.path, media_type=found.media_type, headers=_PUBLIC)
