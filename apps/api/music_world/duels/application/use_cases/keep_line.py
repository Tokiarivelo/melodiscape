"""A player's line to the server, from the first word to the last (requirements 8.7 and 8.8).

Each side may be held by another API worker. Nothing is remembered here about the other one: a letter only says "look",
and what is told to the device is the difference between the room now and the room as it was last told. A lost letter is
therefore made good at the next beat.
"""

import asyncio
from collections.abc import Callable, Coroutine
from datetime import datetime
from typing import Any

from music_world.duels.application.ports import LOOK, Device, Letters, Lines, RoomStore
from music_world.duels.domain.room import (
    DuelMessageInvalidError,
    DuelReplacedError,
    DuelRoomNotFoundError,
    DuelSilentError,
)
from music_world.schemas.duel import DuelClosed, DuelEnter, DuelEntered, DuelLeave, DuelOther, DuelTold

ENTER_WITHIN_SEC = 5.0
BEAT_SEC = 15.0


async def _until_one_ends(*work: Coroutine[Any, Any, None]) -> None:
    tasks = [asyncio.create_task(w) for w in work]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


class KeepLine:
    def __init__(
        self,
        rooms: RoomStore,
        lines: Lines,
        new_line_id: Callable[[], str],
        clock: Callable[[], datetime],
        *,
        enter_within_sec: float = ENTER_WITHIN_SEC,
        beat_sec: float = BEAT_SEC,
    ) -> None:
        self._rooms, self._lines, self._new_line_id, self._clock = rooms, lines, new_line_id, clock
        self._enter_within_sec, self._beat_sec = enter_within_sec, beat_sec

    async def execute(self, room_id: str, device: Device) -> None:
        """Returns when the room is closed; raises when this line ends and the room goes on without it."""
        side = await self._enter(room_id, device)
        line = self._new_line_id()
        # Listening comes before sitting down: whoever sees us sit can already write to us.
        async with self._lines.listen(room_id, side) as letters:
            await self._lines.sit(room_id, side, line)
            try:
                await self._look_again(room_id)
                await device.tell(DuelEntered(kind="entered", side=side))
                await _until_one_ends(
                    self._hear(room_id, side, device), self._tell(room_id, side, line, device, letters)
                )
            finally:
                if await self._lines.stand(room_id, side, line):
                    await self._lines.send(room_id, 1 - side, LOOK)

    async def _enter(self, room_id: str, device: Device) -> int:
        try:
            said = await asyncio.wait_for(device.hear(), self._enter_within_sec)
        except TimeoutError as error:
            raise DuelSilentError("say who you are first") from error
        if not isinstance(said, DuelEnter):
            raise DuelMessageInvalidError("the first message is `enter`")
        room = await self._rooms.get(room_id)
        side = None if room is None or room.is_over(self._clock()) else room.side_of(said.token)
        if side is None:
            raise DuelRoomNotFoundError("no place for this token")
        return side

    async def _look_again(self, room_id: str) -> None:
        """Both sides: the other player, and an older line of the same one."""
        for side in (0, 1):
            await self._lines.send(room_id, side, LOOK)

    async def _hear(self, room_id: str, side: int, device: Device) -> None:
        while True:
            said = await device.hear()
            if isinstance(said, DuelEnter):
                raise DuelMessageInvalidError("already entered")
            if isinstance(said, DuelLeave):
                await self._rooms.remove(room_id)
                await self._look_again(room_id)
                return
            await self._lines.send(room_id, 1 - side, said.model_dump_json(by_alias=True))

    async def _tell(self, room_id: str, side: int, line: str, device: Device, letters: Letters) -> None:
        loop = asyncio.get_running_loop()
        told: str | None = ""  # the other one's line as last told; no line has this name, so the first look tells
        letter: str | None = LOOK
        beat = loop.time() + self._beat_sec
        while True:
            if letter:
                await device.tell(DuelTold.model_validate_json(letter).root)
            if not letter or loop.time() >= beat:
                beat = loop.time() + self._beat_sec
                room = await self._rooms.get(room_id)
                if room is None or room.is_over(self._clock()):
                    await device.tell(DuelClosed(kind="closed"))
                    return
                if not await self._lines.stay(room_id, side, line):
                    raise DuelReplacedError("this player came back on another line")
                await self._rooms.keep(room_id)
                other = await self._lines.line_of(room_id, 1 - side)
                if other != told:
                    told = other
                    await device.tell(DuelOther(kind="other", here=other is not None))
            letter = await letters.next(max(0.0, beat - loop.time()))
