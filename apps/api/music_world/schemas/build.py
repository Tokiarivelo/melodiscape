"""Build contract (`music-world.build.v1`, spec 18 phases 3–4): an object made element by element on the music.

A house is built (foundation, walls, rooms, furniture, roof) and a machine is assembled (parts docking from an exploded
view). Each part is a bounded primitive with a stage, the parts it stands on (`depends_on`), how it arrives and how
heavy its musical event is. Data only: the engine (`apps/web/src/engine/forge/build.ts`) places the parts on the notes.
"""

from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from music_world.schemas.base import ContractModel

SCHEMA_ID = "music-world.build.v1"
MAX_PARTS = 600
MAX_STAGES = 8

BuildId = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_]{1,40}$")]
Hex = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]
Family = Literal["build", "assemble"]
Primitive = Literal["box", "cylinder"]
Arrival = Literal["rise", "drop", "slide", "unfold", "screw", "dock", "grow", "pour"]
Weight = Literal["heavy", "medium", "light", "detail"]
Axis = Literal["x", "y", "z"]


class Vec3(ContractModel):
    x: float = Field(default=0, ge=-50, le=50)
    y: float = Field(default=0, ge=-50, le=50)
    z: float = Field(default=0, ge=-50, le=50)


class Motion(ContractModel):
    """Run stage of a machine: a pure motion of the part from the beat grid."""

    kind: Literal["spin", "piston", "swing", "blink"]
    axis: Axis = "y"
    amount: float = Field(default=1, ge=0, le=10, description="Turns a beat (spin), stroke (piston), radians (swing).")


class BuildStage(ContractModel):
    id: BuildId
    weight: float = Field(default=1, gt=0, le=10, description="Share of the song before snapping to sections.")


class Room(ContractModel):
    id: BuildId
    name: str = Field(min_length=1, max_length=40)


class BuildPart(ContractModel):
    id: BuildId
    primitive: Primitive = "box"
    position: Vec3 = Vec3()
    size: Vec3 = Field(default=Vec3(x=1, y=1, z=1), description="Full size; a cylinder takes x as its diameter.")
    rotation_x: float = Field(default=0, ge=-7, le=7, description="Tilt round x, radians (roof slopes).")
    rotation_y: float = Field(default=0, ge=-7, le=7)
    color: Hex
    stage: BuildId
    room: BuildId | None = None
    depends_on: list[BuildId] = Field(default=[], max_length=8)
    arrival: Arrival = "rise"
    arrival_from: Vec3 = Field(default=Vec3(), description="Offset it comes from (slide, dock, drop, exploded view).")
    weight: Weight = "medium"
    cutaway: bool = Field(default=False, description="Hidden by the cut plane while the rooms are furnished.")
    glow: bool = False
    motion: Motion | None = None

    @model_validator(mode="after")
    def _positive_size(self) -> "BuildPart":
        if min(self.size.x, self.size.y, self.size.z) <= 0:
            raise ValueError("a part needs a positive size")
        return self


class BuildObject(ContractModel):
    schema_: Literal["music-world.build.v1"] = Field(default="music-world.build.v1", alias="schema")
    id: BuildId
    name: str = Field(min_length=1, max_length=60)
    family: Family
    stages: list[BuildStage] = Field(min_length=2, max_length=MAX_STAGES)
    rooms: list[Room] = Field(default=[], max_length=16)
    parts: list[BuildPart] = Field(min_length=1, max_length=MAX_PARTS)

    @model_validator(mode="after")
    def _graph(self) -> "BuildObject":
        stage_index = {s.id: i for i, s in enumerate(self.stages)}
        if len(stage_index) != len(self.stages):
            raise ValueError("stage ids must be unique")
        rooms = {r.id for r in self.rooms}
        seen: dict[str, BuildPart] = {}
        for part in self.parts:
            if part.id in seen:
                raise ValueError(f"duplicate part id {part.id}")
            if part.stage not in stage_index:
                raise ValueError(f"part {part.id}: unknown stage {part.stage}")
            if part.room is not None and part.room not in rooms:
                raise ValueError(f"part {part.id}: unknown room {part.room}")
            for dep in part.depends_on:
                # Listing dependencies before their dependants makes the graph acyclic by construction.
                if dep not in seen:
                    raise ValueError(f"part {part.id}: depends on {dep}, which must come earlier")
                if stage_index[seen[dep].stage] > stage_index[part.stage]:
                    raise ValueError(f"part {part.id}: depends on {dep} of a later stage")
            seen[part.id] = part
        return self
