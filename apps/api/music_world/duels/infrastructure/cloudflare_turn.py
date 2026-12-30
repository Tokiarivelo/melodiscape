"""Cloudflare's relay (Realtime TURN), beside or in place of ours: a second way when ours is full, down or far.

Our key asks for a pass that dies with the room; the key itself never leaves the server. Nothing about the room or the
player is said to Cloudflare here. https://developers.cloudflare.com/realtime/turn/generate-credentials/
"""

from collections.abc import Callable
from datetime import datetime

import httpx
import structlog
from pydantic import BaseModel, Field, ValidationError

from music_world.duels.domain.room import IceServer

log = structlog.get_logger(__name__)

BASE_URL = "https://rtc.live.cloudflare.com"
TIMEOUT_SECONDS = 3.0  # somebody waits for a room; without an answer our own relay is enough
TTL_SECONDS = (60, 172_800)  # what Cloudflare accepts
# Few ways, each of them useful: UDP, then TLS on 443 for the networks that let nothing else out.
WAYS = (
    "stun:stun.cloudflare.com:3478",
    "turn:turn.cloudflare.com:3478?transport=udp",
    "turns:turn.cloudflare.com:443?transport=tcp",
)


class _Server(BaseModel):
    urls: list[str]
    username: str | None = Field(default=None, max_length=256)
    credential: str | None = Field(default=None, max_length=256)


class _Answer(BaseModel):
    iceServers: list[_Server]  # noqa: N815 - Cloudflare's name


class CloudflareTurn:
    def __init__(
        self,
        key_id: str | None,
        key_secret: str | None,
        clock: Callable[[], datetime],
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._key_id, self._key_secret, self._clock = key_id, key_secret, clock
        # One client for all: it keeps the connection, and the cookie that makes the next pass faster.
        self._client = client or httpx.AsyncClient(timeout=TIMEOUT_SECONDS, follow_redirects=False)

    async def servers(self, room_id: str, until: datetime) -> tuple[IceServer, ...]:
        if not self._key_id or not self._key_secret:
            return ()
        shortest, longest = TTL_SECONDS
        ttl = min(longest, max(shortest, int((until - self._clock()).total_seconds())))
        try:
            response = await self._client.post(
                f"{BASE_URL}/v1/turn/keys/{self._key_id}/credentials/generate-ice-servers",
                headers={"Authorization": f"Bearer {self._key_secret}"},
                json={"ttl": ttl},
            )
            response.raise_for_status()
            answer = _Answer.model_validate_json(response.content)
        except (httpx.HTTPError, ValidationError) as error:
            log.warning("duels.cloudflare_relay_failed", error=type(error).__name__)
            return ()
        return tuple(
            IceServer(urls, server.username, server.credential, by="cloudflare")
            for server in answer.iceServers
            if (urls := tuple(url for url in WAYS if url in server.urls))
        )
