"""Results of the use cases."""

from dataclasses import dataclass
from datetime import datetime

from music_world.duels.domain.room import IceServer


@dataclass(frozen=True)
class SeatTaken:
    room_id: str
    side: int
    token: str
    closes_at: datetime
    ice_servers: tuple[IceServer, ...] = ()
