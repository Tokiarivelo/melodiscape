"""A room of two places, reached by its link (20-chibi-duel, requirements 8.7, 8.8 and 8.11)."""

import hashlib
import hmac
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from music_world.shared.errors import MusicWorldError, NotFoundError

# A room nobody is in is forgotten after this long: time enough to send the link with another app, on a phone that
# closes the page's line meanwhile.
ROOM_IDLE = timedelta(minutes=15)
# Whoever is in it, a room does not outlive this: a tab left open must not hold a line for ever.
ROOM_LIFE = timedelta(hours=3)


class DuelRoomNotFoundError(NotFoundError):
    """No such room, or the token has no place in it: the two are not told apart."""

    code = "DUEL_ROOM_NOT_FOUND"


class DuelRoomFullError(MusicWorldError):
    code = "DUEL_ROOM_FULL"


class DuelMessageInvalidError(MusicWorldError):
    code = "DUEL_MESSAGE_INVALID"


class DuelSilentError(MusicWorldError):
    """The line was opened and nobody said who they are."""

    code = "DUEL_SILENT"


class DuelReplacedError(MusicWorldError):
    """The same player came back on a newer line."""

    code = "DUEL_REPLACED"


class DuelLineGoneError(MusicWorldError):
    """The device hung up."""

    code = "DUEL_LINE_GONE"


def seal(token: str) -> str:
    """What is kept of a token: enough to know it again, not to use it."""
    return hashlib.sha256(token.encode()).hexdigest()


type RelayName = Literal["own", "cloudflare"]


@dataclass(frozen=True)
class IceServer:
    urls: tuple[str, ...]
    username: str | None = None
    credential: str | None = None
    by: RelayName = "own"


@dataclass(frozen=True)
class Room:
    id: str
    made_at: datetime
    host: str  # sealed token of side 0
    guest: str | None = None  # sealed token of side 1; None while the place is free

    @property
    def closes_at(self) -> datetime:
        return self.made_at + ROOM_LIFE

    def is_over(self, now: datetime) -> bool:
        return now >= self.closes_at

    def side_of(self, token: str) -> int | None:
        sealed = seal(token)
        for side, seat in enumerate((self.host, self.guest)):
            if seat is not None and hmac.compare_digest(seat, sealed):
                return side
        return None
