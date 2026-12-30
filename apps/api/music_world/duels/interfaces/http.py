"""`/api/duels`: a room by link for two players, and the line that brings their devices together."""

from contextlib import suppress
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Request, WebSocket, WebSocketDisconnect, status
from pydantic import ValidationError
from starlette.websockets import WebSocketState

from music_world.duels.application.dto import SeatTaken
from music_world.duels.domain.room import DuelLineGoneError, DuelMessageInvalidError
from music_world.schemas.duel import MAX_SDP, DuelIceServer, DuelSaid, DuelSays, DuelSeat, DuelTells
from music_world.shared.auth import CurrentCaller
from music_world.shared.container import DuelServices
from music_world.shared.errors import MusicWorldError, RateLimitedError
from music_world.shared.http import ERROR_RESPONSES
from music_world.shared.rate_limit import SlidingWindowLimiter

router = APIRouter(prefix="/api/duels", tags=["duels"])

RoomId = Annotated[str, Path(max_length=32, pattern=r"^[A-Za-z0-9_-]+$")]

MAX_TEXT = MAX_SDP * 2  # line ends are escaped in JSON
MESSAGES_PER_10_SEC = 100  # a device has some ten addresses; two offers in a row stay far below

# A browser cannot read the HTTP status of a refused WebSocket: it is accepted, then closed with one of these codes and
# the error code as the reason.
CLOSE_CODES = {
    "DUEL_MESSAGE_INVALID": 4400,
    "DUEL_ROOM_NOT_FOUND": 4404,
    "DUEL_SILENT": 4408,
    "DUEL_REPLACED": 4409,
    "RATE_LIMITED": 4429,
}


def _services(request: Request) -> DuelServices:
    services: DuelServices = request.app.state.container.duels
    return services


Services = Annotated[DuelServices, Depends(_services)]


def _out(seat: SeatTaken) -> DuelSeat:
    return DuelSeat(
        room=seat.room_id,
        side=seat.side,
        token=seat.token,
        ice_servers=[
            DuelIceServer(by=s.by, urls=list(s.urls), username=s.username, credential=s.credential)
            for s in seat.ice_servers
        ],
        closes_at=seat.closes_at,
    )


def _errors(*codes: int) -> dict[int | str, dict[str, Any]]:
    return {code: ERROR_RESPONSES[code] for code in codes}


@router.post(
    "",
    response_model=DuelSeat,
    response_model_by_alias=True,
    status_code=status.HTTP_201_CREATED,
    summary="Make a room and take its first place",
    responses=_errors(403, 429),
)
async def open_room(services: Services, caller: CurrentCaller) -> DuelSeat:
    if not await services.open_limiter.allow(caller.rate_key):
        raise RateLimitedError("too many rooms, try again later")
    return _out(await services.open_room.execute())


@router.post(
    "/{room_id}/seat",
    response_model=DuelSeat,
    response_model_by_alias=True,
    status_code=status.HTTP_201_CREATED,
    summary="Take the place that is left in a room",
    responses=_errors(403, 404, 409, 422, 429),
)
async def join_room(room_id: RoomId, services: Services, caller: CurrentCaller) -> DuelSeat:
    if not await services.join_limiter.allow(caller.rate_key):
        raise RateLimitedError("too many rooms, try again later")
    return _out(await services.join_room.execute(room_id))


class SocketDevice:
    """A browser behind a WebSocket. What it says is never logged: offers and candidates hold its addresses."""

    def __init__(self, socket: WebSocket) -> None:
        self._socket = socket
        self._messages = SlidingWindowLimiter(MESSAGES_PER_10_SEC, 10.0)

    async def hear(self) -> DuelSays:
        message = await self._socket.receive()
        if message["type"] == "websocket.disconnect":
            raise DuelLineGoneError("hung up")
        if not await self._messages.allow("messages"):
            raise RateLimitedError("too many messages")
        text = message.get("text")
        if not isinstance(text, str) or len(text) > MAX_TEXT:
            raise DuelMessageInvalidError("not a message of a duel")
        try:
            return DuelSaid.model_validate_json(text).root
        except ValidationError:
            raise DuelMessageInvalidError("not a message of a duel") from None  # the cause quotes the message

    async def tell(self, message: DuelTells) -> None:
        try:
            await self._socket.send_text(message.model_dump_json(by_alias=True))
        except WebSocketDisconnect as error:
            raise DuelLineGoneError("hung up") from error


async def _hang_up(socket: WebSocket, code: int, reason: str = "") -> None:
    if socket.client_state is not WebSocketState.CONNECTED:
        return
    with suppress(WebSocketDisconnect):  # the device was quicker: it hung up and we had not heard it yet
        await socket.close(code, reason)


@router.websocket("/{room_id}/line")
async def line(socket: WebSocket, room_id: RoomId) -> None:
    """No cookie is read here: the token of the first message is the only proof, so another site can do nothing with a
    visitor's session. Messages: `DuelSaid` and `DuelTold`."""
    services: DuelServices = socket.app.state.container.duels
    await socket.accept()
    try:
        ip = socket.client.host if socket.client else "unknown"
        if not await services.line_limiter.allow(f"ip:{ip}"):
            raise RateLimitedError("too many lines, try again later")
        await services.keep_line.execute(room_id, SocketDevice(socket))
    except DuelLineGoneError:
        return
    except MusicWorldError as error:
        await _hang_up(socket, CLOSE_CODES[error.code], error.code)
    else:
        await _hang_up(socket, status.WS_1000_NORMAL_CLOSURE)
