"""A player's line, without a network: entering, seeing the other one, letters, coming back, leaving (C.2)."""

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from itertools import count
from typing import Any

import pytest

from music_world.duels.application.use_cases.keep_line import KeepLine
from music_world.duels.domain.room import (
    ROOM_LIFE,
    DuelLineGoneError,
    DuelMessageInvalidError,
    DuelReplacedError,
    DuelRoomNotFoundError,
    DuelSilentError,
    Room,
    seal,
)
from music_world.duels.infrastructure.memory import InMemoryLines, InMemoryRoomStore
from music_world.schemas.duel import DuelSaid

HERE, AWAY = {"kind": "other", "here": True}, {"kind": "other", "here": False}


class FakeDevice:
    def __init__(self) -> None:
        self._said: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()
        self._told: asyncio.Queue[dict[str, Any]] = asyncio.Queue()

    async def hear(self) -> Any:
        said = await self._said.get()
        if said is None:
            raise DuelLineGoneError("hung up")
        return DuelSaid.model_validate(said).root

    async def tell(self, message: Any) -> None:
        self._told.put_nowait(message.model_dump(by_alias=True, exclude_none=True))

    def say(self, **message: Any) -> None:
        self._said.put_nowait(message)

    def hang_up(self) -> None:
        self._said.put_nowait(None)

    async def told(self) -> dict[str, Any]:
        return await asyncio.wait_for(self._told.get(), 2.0)

    def nothing_told(self) -> bool:
        return self._told.empty()


class House:
    """One room with both places taken, and the lines to it."""

    def __init__(self, beat_sec: float = 30.0) -> None:
        self.now = datetime(2026, 12, 30, 20, 0, tzinfo=UTC)
        self.rooms, self.lines = InMemoryRoomStore(), InMemoryLines()
        self.rooms.rooms["room"] = Room("room", self.now, seal("t0"), seal("t1"))
        ids = count()
        self.keep = KeepLine(
            self.rooms,
            self.lines,
            lambda: f"line{next(ids)}",
            lambda: self.now,
            enter_within_sec=0.05,
            beat_sec=beat_sec,
        )

    @asynccontextmanager
    async def line(self, token: str) -> AsyncIterator[tuple[FakeDevice, "asyncio.Task[None]"]]:
        device = FakeDevice()
        device.say(kind="enter", token=token)
        task = asyncio.create_task(self.keep.execute("room", device))
        try:
            yield device, task
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


async def _ends(task: "asyncio.Task[None]") -> None:
    await asyncio.wait_for(task, 2.0)


async def test_both_enter_see_each_other_and_exchange() -> None:
    house = House()
    async with house.line("t0") as (host, _), house.line("t1") as (guest, _):
        assert await host.told() == {"kind": "entered", "side": 0}
        assert await guest.told() == {"kind": "entered", "side": 1}
        seen = await host.told()
        assert (await host.told() if seen == AWAY else seen) == HERE
        seen = await guest.told()
        assert (await guest.told() if seen == AWAY else seen) == HERE
        host.say(kind="offer", call=1, sdp="v=0\r\nhost")
        host.say(kind="candidate", call=1, candidate="a", sdpMid="0", sdpMLineIndex=0)
        guest.say(kind="answer", call=1, sdp="v=0\r\nguest")
        assert await guest.told() == {"kind": "offer", "call": 1, "sdp": "v=0\r\nhost"}
        assert await guest.told() == {
            "kind": "candidate",
            "call": 1,
            "candidate": "a",
            "sdpMid": "0",
            "sdpMLineIndex": 0,
        }
        assert await host.told() == {"kind": "answer", "call": 1, "sdp": "v=0\r\nguest"}
        assert host.nothing_told() and guest.nothing_told()  # nobody hears itself, nothing is said twice


async def test_one_goes_and_comes_back() -> None:
    house = House()
    async with house.line("t0") as (host, host_task):
        assert [await host.told(), await host.told()] == [{"kind": "entered", "side": 0}, AWAY]
        async with house.line("t1") as (guest, task):
            assert await host.told() == HERE
            guest.hang_up()
            with pytest.raises(DuelLineGoneError):
                await _ends(task)
        assert await host.told() == AWAY
        async with house.line("t1") as (guest, _):
            assert await host.told() == HERE
            assert [await guest.told(), await guest.told()] == [{"kind": "entered", "side": 1}, HERE]
        assert not host_task.done()


async def test_a_newer_line_replaces_the_old_one_and_the_other_is_told_again() -> None:
    house = House()
    async with house.line("t0") as (host, _), house.line("t1") as (_, old):
        while await host.told() != HERE:
            pass
        async with house.line("t1") as (guest, new):
            with pytest.raises(DuelReplacedError):
                await _ends(old)
            assert await host.told() == HERE  # side 0 offers again: the old way between them is dead
            assert [await guest.told(), await guest.told()] == [{"kind": "entered", "side": 1}, HERE]
            assert host.nothing_told() and not new.done()


async def test_leaving_closes_the_room_for_both_and_keeps_nothing() -> None:
    house = House()
    async with house.line("t0") as (host, host_task), house.line("t1") as (guest, guest_task):
        while await host.told() != HERE:
            pass
        guest.say(kind="leave")
        await _ends(guest_task)
        assert await host.told() == {"kind": "closed"}
        await _ends(host_task)
    assert house.rooms.rooms == {} and house.lines._at == {} and house.lines._boxes == {}
    async with house.line("t0") as (_, task):
        with pytest.raises(DuelRoomNotFoundError):
            await _ends(task)


async def test_the_beat_ends_a_room_that_is_over_and_finds_what_a_lost_letter_said() -> None:
    house = House(beat_sec=0.03)
    async with house.line("t0") as (host, task):
        assert [await host.told(), await host.told()] == [{"kind": "entered", "side": 0}, AWAY]
        await house.lines.sit("room", 1, "a line whose letter was lost")
        assert await host.told() == HERE
        house.now += ROOM_LIFE
        assert await host.told() == {"kind": "closed"}
        await _ends(task)


async def test_the_beat_goes_on_while_letters_pour_in() -> None:
    house = House(beat_sec=0.03)
    async with house.line("t0") as (host, _):
        assert [await host.told(), await host.told()] == [{"kind": "entered", "side": 0}, AWAY]
        await house.lines.sit("room", 1, "silent")
        told: list[dict[str, Any]] = []
        for i in range(200):
            await house.lines.send("room", 0, f'{{"kind":"offer","call":1,"sdp":"{i}"}}')
            told.append(await host.told())
            if HERE in told:
                break
            await asyncio.sleep(0.001)
        assert HERE in told


@pytest.mark.parametrize(
    ("first", "error"),
    [
        (lambda d: None, DuelSilentError),
        (lambda d: d.say(kind="offer", call=1, sdp="x"), DuelMessageInvalidError),
        (lambda d: d.say(kind="enter", token="stranger"), DuelRoomNotFoundError),
        (lambda d: d.hang_up(), DuelLineGoneError),
    ],
)
async def test_who_does_not_enter_is_refused(
    first: Callable[[FakeDevice], Awaitable[None] | None], error: type[Exception]
) -> None:
    house, device = House(), FakeDevice()
    first(device)
    with pytest.raises(error):
        await house.keep.execute("room", device)
    assert house.lines._at == {}


async def test_entering_twice_is_refused_and_frees_the_place() -> None:
    house = House()
    async with house.line("t0") as (host, task):
        host.say(kind="enter", token="t0")
        with pytest.raises(DuelMessageInvalidError):
            await _ends(task)
        assert await house.lines.line_of("room", 0) is None
