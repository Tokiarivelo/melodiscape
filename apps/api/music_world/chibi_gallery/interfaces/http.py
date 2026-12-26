"""`/api/admin/chibi`: the chibi figurine generations (moderators only: 404 for everyone else)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request
from fastapi.responses import FileResponse

from music_world.chibi_gallery.domain.model import Generation
from music_world.schemas.chibi_gallery import (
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
