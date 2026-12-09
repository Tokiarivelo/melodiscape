"""The director writes the object layout of the template and base plan the user chose (I41, spec 17).

One layout per (song scope, template, plan) is stored: it is returned as is until the user regenerates it or edits it.
A stored layout the mock wrote (no model reachable, spend cap) is offered to the models again at the next request."""

import asyncio
import hashlib
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

import structlog

from music_world.director.application.layout import complete_layout, inventory_of, mock_layout, parse_layout
from music_world.director.application.layout_prompt import LayoutPromptSet
from music_world.director.application.ports import (
    LayoutStore,
    LLMProvider,
    ProjectAnalyses,
    ProjectOwners,
    PromptRequest,
    SpendTracker,
    StoredLayout,
)
from music_world.director.application.summary import summarize
from music_world.director.application.world_kind import WorldKind, uses_plan, world_kind
from music_world.director.domain.demo import DEMO_AUDIO_HASH
from music_world.director.domain.errors import (
    DemoAnalysisMismatchError,
    LayoutInvalidError,
    LayoutNotOwnedError,
    ProviderError,
    RateLimitedError,
)
from music_world.director.domain.providers import MOCK, FallbackReason, ProviderId, fallback_chain
from music_world.director.domain.spend import over_cap
from music_world.schemas.analysis import AnalysisResult
from music_world.schemas.template import MAX_MAP_SEED, WorldLayout

log = structlog.get_logger(__name__)

# Called before the models are asked (not for a stored layout): the route's rate limit, which raises when it is reached.
BeforeModel = Callable[[], Awaitable[None]]


@dataclass(frozen=True)
class LayoutStepSkipped:
    provider: ProviderId
    reason: FallbackReason


@dataclass(frozen=True)
class DirectedLayout:
    layout: WorldLayout
    provider: ProviderId
    model: str
    requested_provider: ProviderId
    fallbacks: list[LayoutStepSkipped] = field(default_factory=list)
    stored: bool = False
    edited: bool = False


@dataclass(frozen=True)
class LayoutTarget:
    """What a layout is for: the world kind, the effective base plan (`""` when the world has none), the inventory."""

    kind: WorldKind
    plan: str
    inventory: list[dict[str, str]]
    digest: str


def layout_target(template: dict[str, Any], plan: str | None) -> LayoutTarget:
    inventory = inventory_of(template)
    kind = world_kind(template, any(i["role"] == "benthic" for i in inventory))
    own = ((template.get("generators") or {}).get("plan")) or "ring"
    effective = (plan or own) if uses_plan(kind) else ""
    digest = hashlib.sha256("|".join(f"{i['kind']}:{i['role']}" for i in inventory).encode()).hexdigest()
    return LayoutTarget(kind, effective, inventory, digest)


def world_seed(audio_hash: str, template_id: str, plan: str) -> int:
    """The seed a stored layout carries: the same world on every play of this (song, template, plan)."""
    raw = hashlib.sha256(f"{audio_hash}|{template_id}|{plan}".encode()).hexdigest()
    return int(raw[:8], 16) % MAX_MAP_SEED


class DirectLayout:
    def __init__(
        self,
        analyses: ProjectAnalyses,
        providers: Mapping[ProviderId, LLMProvider],
        spend: SpendTracker,
        layouts: LayoutStore,
        owners: ProjectOwners,
        *,
        default_provider: ProviderId,
        spend_cap_usd: float,
        timeout_sec: float = 30.0,
    ) -> None:
        self._analyses, self._providers, self._spend = analyses, dict(providers), spend
        self._layouts, self._owners = layouts, owners
        self._default, self._cap, self._timeout = default_provider, spend_cap_usd, timeout_sec
        self._prompts = LayoutPromptSet()

    async def execute(
        self,
        project_id: str,
        template: dict[str, Any],
        provider: ProviderId | None,
        plan: str | None = None,
        regenerate: bool = False,
        before_model: BeforeModel | None = None,
    ) -> DirectedLayout:
        analysis = await self._analyses.execute(project_id)
        scope = f"project:{project_id}"
        return await self.direct(analysis, template, provider, plan, regenerate, scope=scope, before_model=before_model)

    async def direct(
        self,
        analysis: AnalysisResult,
        template: dict[str, Any],
        provider: ProviderId | None,
        plan: str | None = None,
        regenerate: bool = False,
        *,
        scope: str | None = None,
        before_model: BeforeModel | None = None,
    ) -> DirectedLayout:
        requested = provider or self._default
        target = layout_target(template, plan)
        key = scope or f"demo:{analysis.audio_hash}"
        stored = None if regenerate else await self._read(key, template, target)

        def complete(layout: WorldLayout) -> WorldLayout:
            # Every object of the template in the mix, also in layouts stored before the model was asked for it.
            return complete_layout(layout, template, analysis.audio_hash, target.kind, target.plan)

        if stored is not None and (stored.edited or stored.provider != MOCK):
            layout = WorldLayout.model_validate(stored.layout)
            layout = layout if stored.edited else complete(layout)  # the owner's edit comes back as saved
            return DirectedLayout(layout, stored.provider, stored.model, requested, [], True, stored.edited)
        if before_model is not None:
            try:
                await before_model()
            except RateLimitedError:
                if stored is None:
                    raise
                # The stored mock layout, a model call later.
                layout = complete(WorldLayout.model_validate(stored.layout))
                return DirectedLayout(layout, stored.provider, stored.model, requested, [], True)
        directed = await self._ask(analysis, template, target, requested)
        if directed.provider == MOCK and stored is not None:
            # Still no model: the stored mock layout stays (same world), nothing is written.
            layout = complete(WorldLayout.model_validate(stored.layout))
            return DirectedLayout(layout, MOCK, stored.model, requested, directed.fallbacks, True)
        layout = complete(directed.layout)
        if layout.seed is None:
            layout = layout.model_copy(update={"seed": world_seed(analysis.audio_hash, template["id"], target.plan)})
        await self._layouts.put(
            StoredLayout(
                key,
                template["id"],
                target.plan,
                target.digest,
                layout.model_dump(by_alias=True, exclude_none=True),
                directed.provider,
                directed.model,
                self._prompts.version,
            )
        )
        log.info("director.layout_stored", provider=directed.provider, kind=target.kind, regenerate=regenerate)
        return DirectedLayout(layout, directed.provider, directed.model, requested, directed.fallbacks)

    async def save(
        self, project_id: str, caller_id: str, template: dict[str, Any], plan: str | None, layout: WorldLayout
    ) -> DirectedLayout:
        """The owner's edited layout (requirement 2.5): validated against the template, kept until a regenerate."""
        if await self._owners.owner_of(project_id) != caller_id:
            raise LayoutNotOwnedError(f"project {project_id} not found")
        target = layout_target(template, plan)
        checked = parse_layout(layout.model_dump(by_alias=True, exclude_none=True), template)
        if checked is None:
            raise LayoutInvalidError("the layout uses no object of the template, or a patch it does not define")
        scope = f"project:{project_id}"
        previous = await self._layouts.get(scope, template["id"], target.plan)
        if checked.seed is None:
            seed = previous.layout.get("seed") if previous else None
            checked = checked.model_copy(update={"seed": seed})
        provider: ProviderId = previous.provider if previous else MOCK
        model = previous.model if previous else self._providers[MOCK].model
        await self._layouts.put(
            StoredLayout(
                scope,
                template["id"],
                target.plan,
                target.digest,
                checked.model_dump(by_alias=True, exclude_none=True),
                provider,
                model,
                self._prompts.version,
                edited=True,
            )
        )
        return DirectedLayout(checked, provider, model, provider, [], True, True)

    async def _read(self, scope: str, template: dict[str, Any], target: LayoutTarget) -> StoredLayout | None:
        stored = await self._layouts.get(scope, template["id"], target.plan)
        if stored is None or stored.inventory_digest != target.digest:
            return None  # the template changed since: its objects are not the ones laid out
        try:
            WorldLayout.model_validate(stored.layout)
        except ValueError:
            return None
        return stored

    async def _ask(
        self, analysis: AnalysisResult, template: dict[str, Any], target: LayoutTarget, requested: ProviderId
    ) -> DirectedLayout:
        summary = summarize(analysis)
        skipped: list[LayoutStepSkipped] = []
        if requested != MOCK and requested not in self._providers:
            skipped.append(LayoutStepSkipped(requested, "NOT_CONFIGURED"))
        for name in fallback_chain(requested, self._providers):
            chosen = self._providers[name]
            if name == MOCK:
                break
            if over_cap(await self._spend.spent(summary.audio_hash), self._cap):
                skipped.append(LayoutStepSkipped(name, "SPEND_CAP"))
                continue
            schema = WorldLayout.model_json_schema(by_alias=True)
            user = self._prompts.user(summary, target.inventory, target.kind, target.plan)
            request = PromptRequest(self._prompts.system(schema), user, schema, summary)
            try:
                async with asyncio.timeout(self._timeout):
                    reply = await chosen.complete_json(request)
            except TimeoutError:
                skipped.append(LayoutStepSkipped(name, "TIMEOUT"))
                continue
            except ProviderError as exc:
                if exc.cost_usd > 0:
                    await self._spend.add(summary.audio_hash, exc.cost_usd)
                skipped.append(LayoutStepSkipped(name, exc.reason))
                continue
            if reply.cost_usd > 0:
                await self._spend.add(summary.audio_hash, reply.cost_usd)
            layout = parse_layout(reply.data, template)
            if layout is None:
                log.info("director.layout_invalid", provider=name)
                skipped.append(LayoutStepSkipped(name, "INVALID_OUTPUT"))
                continue
            return DirectedLayout(layout, name, chosen.model, requested, skipped)
        raw = mock_layout(template, summary.audio_hash, target.kind, target.plan)
        return DirectedLayout(WorldLayout.model_validate(raw), MOCK, self._providers[MOCK].model, requested, skipped)


class DirectDemoLayout:
    """The layout director on the shipped demo song only (the public demo cannot spend on arbitrary input)."""

    def __init__(self, direct: DirectLayout, demo_audio_hash: str = DEMO_AUDIO_HASH) -> None:
        self._direct, self._hash = direct, demo_audio_hash

    async def execute(
        self,
        analysis: AnalysisResult,
        template: dict[str, Any],
        provider: ProviderId | None,
        plan: str | None = None,
        regenerate: bool = False,
        before_model: BeforeModel | None = None,
    ) -> DirectedLayout:
        if analysis.audio_hash != self._hash:
            raise DemoAnalysisMismatchError("only the demo song analysis is accepted here")
        return await self._direct.direct(analysis, template, provider, plan, regenerate, before_model=before_model)
