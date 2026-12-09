"""Meta Model API adapter for the forge director: OpenAI-compatible `POST /chat/completions` with a JSON schema.

Verified 2026-12-09 against https://dev.meta.ai/docs (models, pricing, chat completions `response_format`). Never logs
prompts, replies or the key.
"""

import asyncio
import json
from typing import Any

import httpx
import structlog

from music_world.forge.application.ports import PlannerReply
from music_world.forge.domain.errors import ForgePlannerError

log = structlog.get_logger(__name__)

TIMEOUT_SEC = 30.0
RETRY_STATUSES = frozenset({429, 500, 502, 503})
MAX_COMPLETION_TOKENS = 400
# USD per 1M tokens (input, output), dev.meta.ai/docs/pricing-rate-limits, 2026-12-09. Unknown ids: the highest.
PRICES: dict[str, tuple[float, float]] = {
    "muse-ember-1.1": (0.07, 0.35),
    "muse-ember-1.0": (0.10, 0.50),
    "muse-spark-1.3-contributor": (0.10, 0.20),
    "muse-spark-1.3": (1.25, 4.25),
}
FALLBACK_PRICE = (4.00, 20.00)


def cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    inp, out = PRICES.get(model, FALLBACK_PRICE)
    return (prompt_tokens * inp + completion_tokens * out) / 1_000_000


class MuseForgePlanner:
    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str = "https://api.meta.ai/v1",
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        backoff_sec: float = 0.5,
    ) -> None:
        if not api_key:
            raise ValueError("META_API_KEY is empty")
        self._model, self._backoff = model, backoff_sec
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=TIMEOUT_SEC,
            transport=transport,
        )

    @property
    def model(self) -> str:
        return self._model

    async def _post(self, body: dict[str, Any]) -> httpx.Response:
        for attempt in range(2):
            try:
                response = await self._client.post("/chat/completions", json=body)
            except httpx.TimeoutException as exc:
                raise ForgePlannerError("TIMEOUT") from exc
            except httpx.HTTPError as exc:
                raise ForgePlannerError("HTTP_ERROR") from exc
            if response.status_code not in RETRY_STATUSES or attempt == 1:
                return response
            await asyncio.sleep(self._backoff)
        raise AssertionError("unreachable")

    async def propose(self, system: str, user: str, schema: dict[str, Any]) -> PlannerReply:
        response = await self._post(
            {
                "model": self._model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "max_completion_tokens": MAX_COMPLETION_TOKENS,
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {"name": "ForgePlan", "schema": schema, "strict": False},
                },
            }
        )
        if response.status_code >= 400:
            log.warning("forge.muse_http_error", status=response.status_code)
            raise ForgePlannerError("RATE_LIMITED" if response.status_code == 429 else "HTTP_ERROR")
        try:
            payload = response.json()
            choice = payload["choices"][0]
            message = choice["message"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ForgePlannerError("INVALID_JSON") from exc
        usage = payload.get("usage") or {}
        cost = cost_usd(self._model, int(usage.get("prompt_tokens") or 0), int(usage.get("completion_tokens") or 0))
        log.info("forge.muse_reply", model=self._model, finish_reason=choice.get("finish_reason"), cost_usd=cost)
        if message.get("refusal") or choice.get("finish_reason") in ("content_filter", "length"):
            raise ForgePlannerError("REFUSED", cost_usd=cost)
        try:
            data = json.loads(message.get("content") or "")
        except (TypeError, ValueError) as exc:
            raise ForgePlannerError("INVALID_JSON", cost_usd=cost) from exc
        if not isinstance(data, dict):
            raise ForgePlannerError("INVALID_JSON", cost_usd=cost)
        return PlannerReply(data, cost)

    async def aclose(self) -> None:
        await self._client.aclose()
