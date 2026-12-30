"""What the rooms need from outside: a memory shared by every API worker, and a way to talk between two of them."""

from contextlib import AbstractAsyncContextManager
from datetime import datetime
from typing import Protocol

from music_world.duels.domain.room import IceServer, Room
from music_world.schemas.duel import DuelSays, DuelTells

# A letter that says nothing but "look at the room again".
LOOK = ""


class RoomStore(Protocol):
    """Rooms, forgotten by themselves `ROOM_IDLE` after the last sign of life."""

    async def add(self, room: Room) -> None: ...
    async def get(self, room_id: str) -> Room | None: ...
    async def take_guest_seat(self, room_id: str, sealed: str) -> bool:
        """False when the place is taken or the room is gone. Only one of two callers at once gets it."""
        ...

    async def keep(self, room_id: str) -> None: ...
    async def remove(self, room_id: str) -> None: ...


class Relay(Protocol):
    """A server that helps two networks to meet."""

    async def servers(self, room_id: str, until: datetime) -> tuple[IceServer, ...]:
        """What a player of this room may use, until then; nothing when there is no relay."""
        ...


class Letters(Protocol):
    async def next(self, within_sec: float) -> str | None:
        """The next letter, or None when nothing came in this time."""
        ...


class Lines(Protocol):
    """Which line each side is on, and letters between the two. A side has one line at a time: the newest."""

    async def sit(self, room_id: str, side: int, line: str) -> None: ...
    async def stay(self, room_id: str, side: int, line: str) -> bool:
        """Still here, said now and then. False when a newer line has the place."""
        ...

    async def stand(self, room_id: str, side: int, line: str) -> bool:
        """Leaves the place; False when it was no longer this line's."""
        ...

    async def line_of(self, room_id: str, side: int) -> str | None: ...
    async def send(self, room_id: str, side: int, letter: str) -> None:
        """Lost when nobody listens: both look at the room when they arrive."""
        ...

    def listen(self, room_id: str, side: int) -> AbstractAsyncContextManager[Letters]:
        """Once entered, no letter is missed."""
        ...


class Device(Protocol):
    """A player's end of the line. Both methods raise `DuelLineGoneError` when it hung up."""

    async def hear(self) -> DuelSays: ...
    async def tell(self, message: DuelTells) -> None: ...
