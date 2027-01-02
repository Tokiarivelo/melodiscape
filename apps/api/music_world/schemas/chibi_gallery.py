"""`GET /api/admin/chibi`: the chibi figurine generations, for moderators only.

The files live in `CHIBI_GALLERY_DIR` (committed at `apps/api/chibi-gallery`, shipped in the API image), never in
`apps/web/public`: some generations are private likenesses, served to moderators only.
"""

from typing import Literal

from pydantic import ConfigDict, Field

from music_world.schemas.base import ContractModel

SCHEMA_ID = "music-world.chibi-gallery.v1"
CAST_SCHEMA_ID = "music-world.chibi-cast.v1"


class ChibiMetric(ContractModel):
    label: str = Field(max_length=80)
    value: str = Field(max_length=80)


class ChibiImage(ContractModel):
    url: str = Field(description="Served by `GET /api/admin/chibi/{generation}/{version}/{file}` (moderators only).")
    caption: str = Field(max_length=120)


type ChibiWearSlot = Literal["hat", "hair", "top", "cape", "gloves", "bottom", "shoes", "prop_r", "prop_l"]


class ChibiWearItem(ContractModel):
    """One piece another figure can wear."""

    slot: ChibiWearSlot
    title: str = Field(max_length=80)
    title_fr: str = Field(max_length=80)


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
    wear_url: str | None = Field(
        default=None,
        description="GLB of this figure's clothes and props as loose pieces, with the measures of its body.",
    )
    wear_items: list[ChibiWearItem] = Field(default_factory=list, max_length=9)
    detail_url: str | None = Field(
        default=None,
        description="Fine detail of the full model (normals and colours), laid on the figure by the cinema mode.",
    )
    place_url: str | None = Field(
        default=None,
        description="GLB of the place this figure belongs to (a stage set with its light in its colours).",
    )
    fight_url: str | None = Field(
        default=None,
        description="Light GLB of the same figure for the duels: the same moves, three levels of detail in one file.",
    )
    moves_url: str | None = Field(
        default=None,
        description="GLB of the short moves of a duel (walk, guard, blows...): joints and clips only.",
    )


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


class ChibiCastMember(ContractModel):
    """A character anyone may see: a song can make and move it, or it only fights."""

    id: str
    title: str = Field(max_length=120)
    model_url: str | None = Field(
        description="Served by `GET /api/chibi/cast/{generation}/{file}` (public); null when it only fights."
    )
    yaw: int = Field(default=0, ge=-180, le=180)
    detail_url: str | None = None
    place_url: str | None = None
    fight_url: str | None = Field(default=None, description="The light version for the duels.")
    moves_url: str | None = Field(default=None, description="The short moves of a duel: joints and clips only.")
    portrait_url: str | None = None


class ChibiCast(ContractModel):
    """The characters anyone may play a song with or fight with, oldest first."""

    model_config = ConfigDict(title="ChibiCast")

    members: list[ChibiCastMember]
