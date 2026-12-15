"""`GET /api/admin/chibi`: the chibi figurine generations, for moderators only.

The files live in `CHIBI_GALLERY_DIR` (committed at `apps/api/chibi-gallery`, shipped in the API image), never in
`apps/web/public`: some generations are private likenesses, served to moderators only.
"""

from pydantic import ConfigDict, Field

from music_world.schemas.base import ContractModel

SCHEMA_ID = "music-world.chibi-gallery.v1"


class ChibiMetric(ContractModel):
    label: str = Field(max_length=80)
    value: str = Field(max_length=80)


class ChibiImage(ContractModel):
    url: str = Field(description="Served by `GET /api/admin/chibi/{generation}/{version}/{file}` (moderators only).")
    caption: str = Field(max_length=120)


class ChibiVersion(ContractModel):
    id: str
    label: str = Field(max_length=80)
    note: str = Field(default="", max_length=600)
    model_url: str | None = Field(description="GLB of this version; null when only images were kept.")
    yaw: int = Field(
        default=0, ge=-180, le=180, description="Turn (degrees about the up axis) that puts the face in front."
    )
    images: list[ChibiImage]
    metrics: list[ChibiMetric]


class ChibiGeneration(ContractModel):
    id: str
    number: int = Field(ge=1)
    title: str = Field(max_length=120)
    date: str = Field(max_length=40, description="As written in the generation log, e.g. 2026-12-14.")
    method: str = Field(max_length=120)
    rights: str = Field(max_length=200, description="Licence or privacy note; render as text.")
    summary: str = Field(default="", max_length=1200)
    files_available: bool = Field(description="False when the generation's files are not on this server.")
    versions: list[ChibiVersion]


class ChibiGallery(ContractModel):
    """Every generation, oldest first."""

    model_config = ConfigDict(title="ChibiGallery")

    generations: list[ChibiGeneration]
