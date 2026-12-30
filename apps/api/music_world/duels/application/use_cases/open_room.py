"""Make a room, and take the place that is left in it."""

from collections.abc import Callable
from datetime import datetime

from music_world.duels.application.dto import SeatTaken
from music_world.duels.application.ports import Relay, RoomStore
from music_world.duels.domain.room import DuelRoomFullError, DuelRoomNotFoundError, Room, seal


class OpenRoom:
    def __init__(
        self,
        rooms: RoomStore,
        relay: Relay,
        new_room_id: Callable[[], str],
        new_token: Callable[[], str],
        clock: Callable[[], datetime],
    ) -> None:
        self._rooms, self._relay, self._clock = rooms, relay, clock
        self._new_room_id, self._new_token = new_room_id, new_token

    async def execute(self) -> SeatTaken:
        token = self._new_token()
        room = Room(id=self._new_room_id(), made_at=self._clock(), host=seal(token))
        await self._rooms.add(room)
        return SeatTaken(room.id, 0, token, room.closes_at, await self._relay.servers(room.id, room.closes_at))


class JoinRoom:
    def __init__(
        self, rooms: RoomStore, relay: Relay, new_token: Callable[[], str], clock: Callable[[], datetime]
    ) -> None:
        self._rooms, self._relay, self._new_token, self._clock = rooms, relay, new_token, clock

    async def execute(self, room_id: str) -> SeatTaken:
        room = await self._rooms.get(room_id)
        if room is None or room.is_over(self._clock()):
            raise DuelRoomNotFoundError("this room is closed or never was")
        token = self._new_token()
        if not await self._rooms.take_guest_seat(room_id, seal(token)):
            raise DuelRoomFullError("two players are already in this room")
        return SeatTaken(room.id, 1, token, room.closes_at, await self._relay.servers(room.id, room.closes_at))
