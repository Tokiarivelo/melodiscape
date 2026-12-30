"""Rooms of the duel on line and what goes over a player's line to the server (20-chibi-duel, phase C).

The server only brings two devices together: it hands over their offers, answers and addresses, then the fight goes from
one device to the other. No button, no result and no name comes here.
"""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import ConfigDict, Field, RootModel

from music_world.schemas.base import ContractModel

SEAT_SCHEMA_ID = "music-world.duel-seat.v1"
SAID_SCHEMA_ID = "music-world.duel-said.v1"
TOLD_SCHEMA_ID = "music-world.duel-told.v1"

MAX_SDP = 16_000  # one data channel is about 500 characters; a browser that adds more still fits
MAX_CANDIDATE = 1_000

type DuelCall = Annotated[
    int, Field(ge=0, le=1_000_000, description="Which call this belongs to: what is left of an older one is dropped.")
]
type DuelSide = Annotated[int, Field(ge=0, le=1, description="0 made the room and makes the offers, 1 came by link.")]


class DuelIceServer(ContractModel):
    """`RTCIceServer`: tells a device its public address, or carries the fight when no direct way exists."""

    by: Literal["own", "cloudflare"] = Field(description="Whose it is: the players may choose between the two.")
    urls: list[str] = Field(min_length=1, max_length=4)
    username: str | None = Field(default=None, max_length=256)
    credential: str | None = Field(default=None, max_length=256, description="Dies with the room.")


class DuelSeat(ContractModel):
    """A place in a room, given once to the one who takes it."""

    model_config = ConfigDict(title="DuelSeat")

    room: str = Field(max_length=32, description="What the link carries.")
    side: DuelSide
    token: str = Field(max_length=64, description="Proves the place, also when coming back; never in an address.")
    ice_servers: list[DuelIceServer] = Field(max_length=4, description="Empty: devices of the same network only.")
    closes_at: datetime = Field(description="The room is over at this time, whoever is in it.")


class DuelEnter(ContractModel):
    """First message of a line."""

    kind: Literal["enter"]
    token: str = Field(min_length=1, max_length=64)


class DuelOffer(ContractModel):
    kind: Literal["offer"]
    call: DuelCall
    sdp: str = Field(min_length=1, max_length=MAX_SDP)


class DuelAnswer(ContractModel):
    kind: Literal["answer"]
    call: DuelCall
    sdp: str = Field(min_length=1, max_length=MAX_SDP)


class DuelCandidate(ContractModel):
    """One way to reach a device (`RTCIceCandidateInit`); an empty `candidate` says that there are no more."""

    kind: Literal["candidate"]
    call: DuelCall
    candidate: str = Field(max_length=MAX_CANDIDATE)
    sdp_mid: str | None = Field(default=None, max_length=64)
    sdp_m_line_index: int | None = Field(default=None, ge=0, le=64)
    username_fragment: str | None = Field(default=None, max_length=256)


class DuelLeave(ContractModel):
    """Leaves for good: the room is closed for both."""

    kind: Literal["leave"]


class DuelEntered(ContractModel):
    kind: Literal["entered"]
    side: DuelSide


class DuelOther(ContractModel):
    """The other one is here or not. Said again as "here" when it came back on a new line: side 0 then offers again."""

    kind: Literal["other"]
    here: bool


class DuelClosed(ContractModel):
    """Last message: one of the two left for good, or the room is over."""

    kind: Literal["closed"]


# Flat on purpose (no alias inside another): the web gets one zod union told apart by `kind`.
DuelSays = DuelEnter | DuelOffer | DuelAnswer | DuelCandidate | DuelLeave
DuelTells = DuelEntered | DuelOther | DuelOffer | DuelAnswer | DuelCandidate | DuelClosed


class DuelSaid(RootModel[Annotated[DuelSays, Field(discriminator="kind")]]):
    """From a device to the server. Offers, answers and candidates are handed to the other one as they are."""

    model_config = ConfigDict(title="DuelSaid")


class DuelTold(RootModel[Annotated[DuelTells, Field(discriminator="kind")]]):
    """From the server to a device."""

    model_config = ConfigDict(title="DuelTold")
