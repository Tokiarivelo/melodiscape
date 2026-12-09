from music_world.shared.errors import MusicWorldError


class ForgePlannerError(MusicWorldError):
    """A model gave no usable forge plan (timeout, HTTP, refusal, invalid JSON). Never shown: the mock answers."""

    code = "FORGE_PLANNER_FAILED"

    def __init__(self, reason: str, *, cost_usd: float = 0.0) -> None:
        super().__init__(reason)
        self.reason, self.cost_usd = reason, cost_usd


class CollectionFullError(MusicWorldError):
    """The user's forge collection holds its maximum of objects: delete one first."""

    code = "FORGE_COLLECTION_FULL"
