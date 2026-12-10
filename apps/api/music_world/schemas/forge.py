"""Forge plan contract (`music-world.forge-plan.v1`, spec 18 phase 5): which object a song makes, and its look.

The director only chooses *what* (object, rim colour, block material, title) from a short song summary; *when* comes
from the analysis on the web (requirement 1). Data only, validated, never executed.
"""

from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from music_world.schemas.base import ContractModel

SCHEMA_ID = "music-world.forge-plan.v1"
COLLECTION_SCHEMA_ID = "music-world.forge-collection.v1"

ForgeFamily = Literal["sculpt", "build", "assemble"]
ForgeObjectId = Literal[
    "iron-warden",
    "lyra-strand",
    "bassbreaker",
    "echo-fox",
    "hollow-regent",
    "lion-study",
    "cottage",
    "lighthouse",
    "townhouse",
    "music-box",
]
BlockMaterial = Literal["stone", "clay", "wood", "ice"]
Hex = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]


class SongSummary(ContractModel):
    """What the director may know of a song: numbers only, never lyrics."""

    duration_sec: float = Field(gt=0, le=3600)
    tempo_bpm: float = Field(ge=0, le=400)
    minor: bool = False
    energy: float = Field(ge=0, le=1, description="Mean RMS energy, 0–1.")


class ForgePlanRequest(ContractModel):
    song: SongSummary
    family: ForgeFamily | Literal["any"] = "any"


class ForgePlan(ContractModel):
    schema_: Literal["music-world.forge-plan.v1"] = Field(default="music-world.forge-plan.v1", alias="schema")
    object_id: ForgeObjectId
    family: ForgeFamily
    rim: Hex = Field(description="Colour of the rim light and the glowing accents.")
    block_material: BlockMaterial
    title: str = Field(min_length=1, max_length=40)
    seed: int = Field(ge=0, le=2**31 - 1)
    provider: Literal["mock", "muse"] = "mock"
    model: str = Field(default="forge-mood-1", max_length=64, description="Model id, or the mock's version.")


class ForgedObjectCreate(ContractModel):
    """A finished object to keep in the signed-in user's collection (spec 18 task 9.2): enough to replay the making."""

    object_id: ForgeObjectId
    family: ForgeFamily
    title: str = Field(min_length=1, max_length=40)
    rim: Hex = "#58f0a0"
    block_material: BlockMaterial = "stone"
    seed: int = Field(default=0, ge=0, le=2**31 - 1)
    song_id: str | None = Field(default=None, max_length=64, description="Project id of the song; none for the demo.")
    song_title: str = Field(min_length=1, max_length=120)


class ForgedObject(ForgedObjectCreate):
    id: str = Field(max_length=64)
    created_at: str = Field(description="ISO 8601 UTC.")


class ForgedObjectList(ContractModel):
    schema_: Literal["music-world.forge-collection.v1"] = Field(
        default="music-world.forge-collection.v1", alias="schema"
    )
    items: list[ForgedObject] = Field(max_length=200)
    limit: int = Field(ge=1, le=200)
