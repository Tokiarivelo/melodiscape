"""Rooms in the memory of one process: tests, and an API without Redis."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import replace

from music_world.duels.domain.room import Room


class InMemoryRoomStore:
    def __init__(self) -> None:
        self.rooms: dict[str, Room] = {}

    async def add(self, room: Room) -> None:
        self.rooms[room.id] = room

    async def get(self, room_id: str) -> Room | None:
        return self.rooms.get(room_id)

    async def take_guest_seat(self, room_id: str, sealed: str) -> bool:
        room = self.rooms.get(room_id)
        if room is None or room.guest is not None:
            return False
        self.rooms[room_id] = replace(room, guest=sealed)
        return True

    async def keep(self, room_id: str) -> None:
        pass

    async def remove(self, room_id: str) -> None:
        self.rooms.pop(room_id, None)


class _Letters:
    def __init__(self) -> None:
        self.queue: asyncio.Queue[str] = asyncio.Queue()

    async def next(self, within_sec: float) -> str | None:
        try:
            return await asyncio.wait_for(self.queue.get(), within_sec)
        except TimeoutError:
            return None


class InMemoryLines:
    def __init__(self) -> None:
        self._at: dict[tuple[str, int], str] = {}
        self._boxes: dict[tuple[str, int], list[_Letters]] = {}

    async def sit(self, room_id: str, side: int, line: str) -> None:
        self._at[room_id, side] = line

    async def stay(self, room_id: str, side: int, line: str) -> bool:
        return self._at.setdefault((room_id, side), line) == line

    async def stand(self, room_id: str, side: int, line: str) -> bool:
        if self._at.get((room_id, side)) != line:
            return False
        del self._at[room_id, side]
        return True

    async def line_of(self, room_id: str, side: int) -> str | None:
        return self._at.get((room_id, side))

    async def send(self, room_id: str, side: int, letter: str) -> None:
        for box in self._boxes.get((room_id, side), []):
            box.queue.put_nowait(letter)

    @asynccontextmanager
    async def listen(self, room_id: str, side: int) -> AsyncIterator[_Letters]:
        box = _Letters()
        boxes = self._boxes.setdefault((room_id, side), [])
        boxes.append(box)
        try:
            yield box
        finally:
            boxes.remove(box)
            if not boxes:
                self._boxes.pop((room_id, side), None)
