"""Shared data contracts: the single source of truth for Python and TypeScript.

Every exported model is registered in `EXPORTED` with its versioned schema id
(`music-world.<name>.v<N>`). `make schemas` exports them to `packages/schemas`
and generates TS types + zod validators in `apps/web/src/templates/generated`.
"""

from pydantic import BaseModel

from music_world.schemas import (
    account,
    analysis,
    build,
    chibi_gallery,
    director,
    duel,
    edits,
    forge,
    health,
    job,
    project,
    shape,
    store,
    template,
)
from music_world.schemas.account import AuthSession
from music_world.schemas.analysis import AnalysisResult
from music_world.schemas.build import BuildObject
from music_world.schemas.chibi_gallery import ChibiCast, ChibiGallery
from music_world.schemas.director import DirectorProviders, DirectorResult, LayoutResult
from music_world.schemas.duel import DuelSaid, DuelSeat, DuelTold
from music_world.schemas.edits import LayoutEdits
from music_world.schemas.forge import ForgedObjectList, ForgePlan
from music_world.schemas.health import DependencyChecks, Health
from music_world.schemas.job import Job, JobAccepted
from music_world.schemas.project import Project, ProjectCreated
from music_world.schemas.shape import ShapeRecipe
from music_world.schemas.store import ModerationQueue, StoreTemplate, StoreTemplatePage
from music_world.schemas.template import WorldTemplate

EXPORTED: dict[str, type[BaseModel]] = {
    analysis.SCHEMA_ID: AnalysisResult,
    build.SCHEMA_ID: BuildObject,
    chibi_gallery.SCHEMA_ID: ChibiGallery,
    chibi_gallery.CAST_SCHEMA_ID: ChibiCast,
    director.PROVIDERS_SCHEMA_ID: DirectorProviders,
    director.RESULT_SCHEMA_ID: DirectorResult,
    director.LAYOUT_SCHEMA_ID: LayoutResult,
    duel.SEAT_SCHEMA_ID: DuelSeat,
    duel.SAID_SCHEMA_ID: DuelSaid,
    duel.TOLD_SCHEMA_ID: DuelTold,
    edits.SCHEMA_ID: LayoutEdits,
    forge.SCHEMA_ID: ForgePlan,
    forge.COLLECTION_SCHEMA_ID: ForgedObjectList,
    health.SCHEMA_ID: Health,
    job.SCHEMA_ID: Job,
    job.ACCEPTED_SCHEMA_ID: JobAccepted,
    project.SCHEMA_ID: Project,
    project.CREATED_SCHEMA_ID: ProjectCreated,
    shape.SCHEMA_ID: ShapeRecipe,
    account.SESSION_SCHEMA_ID: AuthSession,
    store.TEMPLATE_SCHEMA_ID: StoreTemplate,
    store.PAGE_SCHEMA_ID: StoreTemplatePage,
    store.QUEUE_SCHEMA_ID: ModerationQueue,
    template.SCHEMA_ID: WorldTemplate,
}

__all__ = [
    "EXPORTED",
    "AnalysisResult",
    "AuthSession",
    "BuildObject",
    "ChibiCast",
    "ChibiGallery",
    "DependencyChecks",
    "DirectorProviders",
    "DirectorResult",
    "DuelSaid",
    "DuelSeat",
    "DuelTold",
    "ForgePlan",
    "ForgedObjectList",
    "Health",
    "LayoutEdits",
    "ModerationQueue",
    "Job",
    "JobAccepted",
    "Project",
    "ProjectCreated",
    "StoreTemplate",
    "StoreTemplatePage",
    "WorldTemplate",
]
