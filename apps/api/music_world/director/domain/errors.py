"""Director errors. `ProviderError` never reaches HTTP: the use case falls back to the next provider."""

from music_world.director.domain.providers import FallbackReason
from music_world.shared.errors import MusicWorldError, NotFoundError, RateLimitedError

__all__ = [
    "DemoAnalysisMismatchError",
    "LayoutInvalidError",
    "LayoutNotOwnedError",
    "ProviderError",
    "RateLimitedError",
]


class ProviderError(Exception):
    """A provider call failed (timeout, HTTP, refusal, invalid JSON). Carries no model output."""

    def __init__(self, reason: FallbackReason, message: str = "", *, cost_usd: float = 0.0) -> None:
        super().__init__(message or reason)
        self.reason: FallbackReason = reason
        self.cost_usd = cost_usd  # tokens already billed (refusal, truncated or invalid reply)


class DemoAnalysisMismatchError(MusicWorldError):
    code = "DEMO_ANALYSIS_MISMATCH"


class LayoutNotOwnedError(NotFoundError):
    """Only the owner of a project saves its layouts; anyone else gets the 404 of a missing project."""

    code = "PROJECT_NOT_FOUND"


class LayoutInvalidError(MusicWorldError):
    """A saved layout uses no object of the template, or patches it does not define."""

    code = "LAYOUT_INVALID"
