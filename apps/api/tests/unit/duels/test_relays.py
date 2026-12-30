"""Relays of the duel: what each gives, and that one without the other is enough (20-chibi-duel C.2b, C.3)."""

import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from pydantic import SecretStr

from music_world.duels.infrastructure.cloudflare_turn import CloudflareTurn
from music_world.duels.infrastructure.coturn import Coturn
from music_world.duels.infrastructure.relays import Relays
from music_world.shared.settings import Settings

NOW = datetime(2026, 12, 30, 20, 0, tzinfo=UTC)
UNTIL = NOW + timedelta(hours=3)
ANSWER = {
    "iceServers": [
        {"urls": ["stun:stun.cloudflare.com:3478", "stun:stun.cloudflare.com:443"]},
        {
            "urls": [
                "turn:turn.cloudflare.com:3478?transport=udp",
                "turn:turn.cloudflare.com:3478?transport=tcp",
                "turns:turn.cloudflare.com:5349?transport=tcp",
                "turns:turn.cloudflare.com:443?transport=tcp",
                "turn:elsewhere.example:3478?transport=udp",
            ],
            "username": "u" * 126,
            "credential": "c",
        },
    ]
}


def _cloudflare(answer: httpx.Response | Exception, asked: list[httpx.Request] | None = None) -> CloudflareTurn:
    def handle(request: httpx.Request) -> httpx.Response:
        if asked is not None:
            asked.append(request)
        if isinstance(answer, Exception):
            raise answer
        return answer

    return CloudflareTurn("key", "k1secret", lambda: NOW, httpx.AsyncClient(transport=httpx.MockTransport(handle)))


async def test_our_relay_signs_a_pass_that_dies_with_the_room() -> None:
    stun, turn = await Coturn("mw.example", "secret").servers("room", NOW)
    assert (stun.urls, stun.credential) == (("stun:mw.example:3478",), None)
    assert (turn.username, turn.credential) == ("1798660800:room", "C+KDK1mBL5uot4xLJ6OtqNw5On8=")
    assert await Coturn("mw.example", "").servers("room", NOW) == ()
    assert await Coturn(None, "secret").servers("room", NOW) == ()


async def test_cloudflare_gives_a_pass_as_long_as_the_room_and_hears_nothing_of_it() -> None:
    asked: list[httpx.Request] = []
    stun, turn = await _cloudflare(httpx.Response(201, json=ANSWER), asked).servers("the-room", UNTIL)
    assert (stun.by, stun.urls) == ("cloudflare", ("stun:stun.cloudflare.com:3478",))
    assert turn.urls == ("turn:turn.cloudflare.com:3478?transport=udp", "turns:turn.cloudflare.com:443?transport=tcp")
    assert (turn.username, turn.credential, turn.by) == ("u" * 126, "c", "cloudflare")
    assert asked[0].headers["authorization"] == "Bearer k1secret"
    assert json.loads(asked[0].content) == {"ttl": 3 * 3600}
    assert "the-room" not in str(asked[0].url)


@pytest.mark.parametrize(("until", "ttl"), [(NOW, 60), (NOW + timedelta(days=9), 172_800)])
async def test_the_pass_keeps_to_the_lengths_cloudflare_takes(until: datetime, ttl: int) -> None:
    asked: list[httpx.Request] = []
    await _cloudflare(httpx.Response(201, json=ANSWER), asked).servers("r", until)
    assert json.loads(asked[0].content) == {"ttl": ttl}


@pytest.mark.parametrize(
    "answer",
    [
        httpx.ConnectTimeout("late"),
        httpx.Response(401, json={}),
        httpx.Response(200, text="<html>"),
        httpx.Response(200, json={"iceServers": {}}),
    ],
)
async def test_when_cloudflare_does_not_answer_ours_is_enough(answer: httpx.Response | Exception) -> None:
    both = Relays(Coturn("mw.example", "secret"), _cloudflare(answer))
    assert [server.by for server in await both.servers("r", UNTIL)] == ["own", "own"]


async def test_both_are_given_at_once_and_none_without_a_key() -> None:
    both = Relays(Coturn("mw.example", "secret"), _cloudflare(httpx.Response(201, json=ANSWER)))
    assert [server.by for server in await both.servers("r", UNTIL)] == ["own", "own", "cloudflare", "cloudflare"]
    assert await Relays(Coturn(None, None), CloudflareTurn(None, None, lambda: NOW)).servers("r", UNTIL) == ()


def test_production_wants_both_halves_of_the_key() -> None:
    def errors(key_id: str | None, secret: str | None) -> int:
        settings = Settings(
            app_env="production",
            cloudflare_turn_key_id=key_id,
            cloudflare_turn_key_secret=None if secret is None else SecretStr(secret),
        )
        return sum("CLOUDFLARE" in error for error in settings.production_errors())

    assert [errors(None, None), errors("", ""), errors("a", "b")] == [0, 0, 0]
    assert [errors("a", None), errors("a", ""), errors(None, "b")] == [1, 1, 1]
