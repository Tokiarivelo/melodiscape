"""Rooms of the duel: places, tokens and the two stores (20-chibi-duel C.2)."""

import asyncio
import os
import secrets
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st
from redis.asyncio import Redis
from redis.exceptions import RedisError

from music_world.duels.application.ports import Lines, RoomStore
from music_world.duels.application.use_cases.open_room import JoinRoom, OpenRoom
from music_world.duels.domain.room import ROOM_LIFE, DuelRoomFullError, DuelRoomNotFoundError, Room, seal
from music_world.duels.infrastructure.coturn import Coturn
from music_world.duels.infrastructure.memory import InMemoryLines, InMemoryRoomStore
from music_world.duels.infrastructure.redis_rooms import RedisLines, RedisRoomStore

NO_RELAY = Coturn(None, None)
NOW = datetime(2026, 12, 30, 20, 0, tzinfo=UTC)


@given(st.text(min_size=1), st.text(min_size=1), st.text(min_size=1))
def test_a_token_opens_its_own_place_and_no_other(host: str, guest: str, other: str) -> None:
    room = Room("r", NOW, seal(host), seal(guest))
    assert room.side_of(host) == 0
    assert room.side_of(guest) == (0 if guest == host else 1)
    assert (room.side_of(other) is None) == (other not in (host, guest))
    assert Room("r", NOW, seal(host)).side_of(guest) == (0 if guest == host else None)


@given(st.integers(min_value=0, max_value=2 * int(ROOM_LIFE.total_seconds())))
def test_a_room_is_over_at_the_time_it_announced(seconds: int) -> None:
    room, now = Room("r", NOW, "h"), NOW + timedelta(seconds=seconds)
    assert room.is_over(now) == (now >= room.closes_at)


Stores = tuple[RoomStore, Lines, Lines]


@pytest.fixture(params=["memory", pytest.param("redis", marks=pytest.mark.slow)])
async def stores(request: pytest.FixtureRequest) -> AsyncIterator[Stores]:
    """The same promises from both; with Redis the two `Lines` are two workers that share nothing else."""
    if request.param == "memory":
        lines = InMemoryLines()
        yield InMemoryRoomStore(), lines, lines
        return
    url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    one, two = Redis.from_url(url), Redis.from_url(url)
    try:
        await one.ping()
    except (RedisError, OSError):
        pytest.skip("no Redis here")
    yield RedisRoomStore(one), RedisLines(one), RedisLines(two)
    await one.aclose()
    await two.aclose()


def _room() -> Room:
    return Room(f"test-{secrets.token_hex(8)}", NOW, "host")


async def test_a_room_is_kept_as_it_was_and_removed(stores: Stores) -> None:
    rooms, _, _ = stores
    room = _room()
    assert await rooms.get(room.id) is None
    await rooms.add(room)
    assert await rooms.get(room.id) == room
    await rooms.keep(room.id)
    await rooms.remove(room.id)
    assert await rooms.get(room.id) is None


async def test_one_of_many_gets_the_free_place(stores: Stores) -> None:
    rooms, _, _ = stores
    room = _room()
    await rooms.add(room)
    taken = await asyncio.gather(*(rooms.take_guest_seat(room.id, f"g{i}") for i in range(8)))
    kept = await rooms.get(room.id)
    assert sum(taken) == 1 and kept is not None and kept.guest == f"g{taken.index(True)}"
    await rooms.remove(room.id)
    assert not await rooms.take_guest_seat(room.id, "late")
    assert await rooms.get(room.id) is None  # a closed room is not opened again by a late guest


async def test_the_newest_line_has_the_place(stores: Stores) -> None:
    _, here, there = stores
    room = _room().id
    await here.sit(room, 0, "old")
    assert await there.line_of(room, 0) == "old" and await there.line_of(room, 1) is None
    await there.sit(room, 0, "new")
    assert not await here.stay(room, 0, "old") and not await here.stand(room, 0, "old")
    assert await there.stay(room, 0, "new") and await here.line_of(room, 0) == "new"
    assert await there.stand(room, 0, "new") and await here.line_of(room, 0) is None
    assert await here.stay(room, 0, "back")  # a beat that came too late takes the empty place again
    assert await here.stand(room, 0, "back")


async def test_letters_go_to_their_side_in_order(stores: Stores) -> None:
    _, here, there = stores
    room = _room().id
    await there.send(room, 0, "nobody listens yet")
    async with here.listen(room, 0) as letters:
        for letter in ("", "é1", "2"):
            await there.send(room, 0, letter)
        await there.send(room, 1, "for the other side")
        assert [await letters.next(2.0) for _ in range(3)] == ["", "é1", "2"]
        assert await letters.next(0.05) is None


async def test_open_then_join_then_full() -> None:
    rooms, now = InMemoryRoomStore(), [NOW]
    tokens = iter(["host-token", "guest-token", "third-token"])
    make = OpenRoom(rooms, NO_RELAY, lambda: "room", lambda: next(tokens), lambda: now[0])
    join = JoinRoom(rooms, NO_RELAY, lambda: next(tokens), lambda: now[0])
    host = await make.execute()
    guest = await join.execute("room")
    assert (host.side, guest.side, host.closes_at) == (0, 1, NOW + ROOM_LIFE)
    assert "host-token" not in repr(rooms.rooms) and "guest-token" not in repr(rooms.rooms)
    with pytest.raises(DuelRoomFullError):
        await join.execute("room")
    with pytest.raises(DuelRoomNotFoundError):
        await join.execute("elsewhere")
    now[0] = NOW + ROOM_LIFE
    with pytest.raises(DuelRoomNotFoundError):
        await join.execute("room")


def test_a_pass_for_the_relay_is_signed_and_dies_with_the_room() -> None:
    """Expected value from openssl: `printf 1798660800:room | openssl dgst -sha1 -hmac secret -binary | base64`."""
    turn = Coturn("mw.example", "secret").servers("room", NOW)[1]
    assert (turn.username, turn.credential) == ("1798660800:room", "C+KDK1mBL5uot4xLJ6OtqNw5On8=")
    assert Coturn("mw.example", "").servers("room", NOW) == Coturn(None, "secret").servers("room", NOW) == ()
