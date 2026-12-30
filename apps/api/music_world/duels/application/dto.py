"""Results of the use cases."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class SeatTaken:
    room_id: str
    side: int
    token: str
    closes_at: datetime
