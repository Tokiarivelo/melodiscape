"""Several relays at once. A device tries them all and keeps what works, so a full or dead one costs nothing."""

import asyncio
from datetime import datetime

from music_world.duels.application.ports import Relay
from music_world.duels.domain.room import IceServer


class Relays:
    def __init__(self, *relays: Relay) -> None:
        self._relays = relays

    async def servers(self, room_id: str, until: datetime) -> tuple[IceServer, ...]:
        found = await asyncio.gather(*(relay.servers(room_id, until) for relay in self._relays))
        return tuple(server for servers in found for server in servers)
