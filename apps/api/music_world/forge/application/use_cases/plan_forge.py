from music_world.forge.domain.plan import choose_forge_plan
from music_world.schemas.forge import ForgePlan, ForgePlanRequest


class PlanForge:
    """Chooses what a song makes in the forge and its look (deterministic mock, no model call, no spend)."""

    async def execute(self, cmd: ForgePlanRequest) -> ForgePlan:
        return choose_forge_plan(cmd.song, cmd.family)
