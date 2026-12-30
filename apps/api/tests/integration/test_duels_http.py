"""`/api/duels`: rooms, places, and the line over a real WebSocket (20-chibi-duel C.2)."""

import json
from collections.abc import Iterator
from typing import Any

import pytest
from starlette.testclient import TestClient, WebSocketTestSession
from starlette.websockets import WebSocket, WebSocketDisconnect

from music_world.duels.interfaces.http import MAX_TEXT, MESSAGES_PER_10_SEC, _hang_up
from music_world.shared.container import DUEL_ROOMS_PER_HOUR
from tests.integration.test_accounts_http import SECRET_HEADER, _app

HERE, AWAY = {"kind": "other", "here": True}, {"kind": "other", "here": False}


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(_app(turn_secret="t" * 40, public_base_url="https://mw.example"), base_url="https://test") as c:
        yield c


def _enter(line: WebSocketTestSession, seat: dict[str, Any]) -> list[dict[str, Any]]:
    line.send_json({"kind": "enter", "token": seat["token"]})
    return [line.receive_json(), line.receive_json()]


def _closed(line: WebSocketTestSession) -> tuple[int, str]:
    with pytest.raises(WebSocketDisconnect) as end:
        while True:
            line.receive_json()
    return end.value.code, end.value.reason or ""


def test_a_room_by_link_from_the_first_word_to_the_last(client: TestClient) -> None:
    made = client.post("/api/duels")
    host = made.json()
    joined = client.post(f"/api/duels/{host['room']}/seat")
    guest = joined.json()
    full = client.post(f"/api/duels/{host['room']}/seat")
    assert (made.status_code, joined.status_code) == (201, 201)
    assert set(host) == {"room", "side", "token", "iceServers", "closesAt"}
    assert (host["side"], guest["side"], guest["room"]) == (0, 1, host["room"])
    assert host["token"] != guest["token"]
    stun, turn = guest["iceServers"]
    assert stun["urls"] == ["stun:mw.example:3478"] and stun["credential"] is None
    assert turn["urls"][0] == "turn:mw.example:3478?transport=udp" and turn["username"].endswith(host["room"])
    assert (full.status_code, full.json()["error"]["code"]) == (409, "DUEL_ROOM_FULL")

    path = f"/api/duels/{host['room']}/line"
    with client.websocket_connect(path) as one, client.websocket_connect(path) as two:
        assert _enter(one, host) == [{"kind": "entered", "side": 0}, AWAY]
        assert _enter(two, guest) == [{"kind": "entered", "side": 1}, HERE]
        assert one.receive_json() == HERE
        one.send_json({"kind": "offer", "call": 1, "sdp": "v=0\r\n"})
        assert two.receive_json() == {"kind": "offer", "call": 1, "sdp": "v=0\r\n"}
        two.close()
        assert one.receive_json() == AWAY
        with client.websocket_connect(path) as again:
            assert _enter(again, guest) == [{"kind": "entered", "side": 1}, HERE]
            assert one.receive_json() == HERE
            again.send_json({"kind": "leave"})
            assert one.receive_json() == {"kind": "closed"}
            assert _closed(one)[0] == 1000
    gone = client.post(f"/api/duels/{host['room']}/seat")
    assert (gone.status_code, gone.json()["error"]["code"]) == (404, "DUEL_ROOM_NOT_FOUND")


def test_without_a_secret_there_is_no_relay() -> None:
    with TestClient(_app(), base_url="https://test") as c:
        assert c.post("/api/duels").json()["iceServers"] == []


def test_a_stranger_and_an_unknown_room_get_the_same_answer(client: TestClient) -> None:
    room = client.post("/api/duels").json()["room"]
    ends = []
    for path in (f"/api/duels/{room}/line", "/api/duels/nowhere/line"):
        with client.websocket_connect(path) as line:
            line.send_json({"kind": "enter", "token": "stranger"})
            ends.append(_closed(line))
    assert ends == [(4404, "DUEL_ROOM_NOT_FOUND")] * 2


@pytest.mark.parametrize(
    "text",
    [
        "hello",
        "[]",
        '{"kind":"buttons","sdp":"x"}',
        '{"kind":"offer","call":1,"sdp":"x","more":1}',
        '{"kind":"candidate","call":1,"candidate":"' + "x" * 1001 + '"}',
        json.dumps({"kind": "offer", "call": 1, "sdp": "x" * MAX_TEXT}),
        b"\x00\x01",
    ],
)
def test_what_is_not_a_message_ends_the_line(client: TestClient, text: str | bytes) -> None:
    seat = client.post("/api/duels").json()
    with client.websocket_connect(f"/api/duels/{seat['room']}/line") as line:
        _enter(line, seat)
        line.send_bytes(text) if isinstance(text, bytes) else line.send_text(text)
        assert _closed(line) == (4400, "DUEL_MESSAGE_INVALID")


async def test_refusing_a_device_that_already_hung_up_is_not_an_error() -> None:
    async def receive() -> dict[str, Any]:
        return {"type": "websocket.connect"}

    async def send(message: Any) -> None:
        if message["type"] == "websocket.close":
            raise OSError("gone")  # what uvicorn does when the peer closed first

    socket = WebSocket({"type": "websocket"}, receive, send)
    await socket.accept()
    await _hang_up(socket, 4429, "RATE_LIMITED")


def test_a_device_that_talks_too_much_is_cut(client: TestClient) -> None:
    seat = client.post("/api/duels").json()
    with client.websocket_connect(f"/api/duels/{seat['room']}/line") as line:
        _enter(line, seat)
        for _ in range(MESSAGES_PER_10_SEC):
            line.send_json({"kind": "candidate", "call": 1, "candidate": ""})
        assert _closed(line) == (4429, "RATE_LIMITED")


def test_rooms_are_counted_and_a_signed_in_player_needs_csrf(client: TestClient) -> None:
    made = [client.post("/api/duels").status_code for _ in range(DUEL_ROOMS_PER_HOUR + 1)]
    assert made == [201] * DUEL_ROOMS_PER_HOUR + [429]
    client.post("/api/auth/google", json={"email": "ada@example.com"}, headers=SECRET_HEADER)
    without = client.post("/api/duels")
    signed = client.post("/api/duels", headers={"X-CSRF-Token": client.cookies["mw_csrf"]})
    assert (without.status_code, without.json()["error"]["code"]) == (403, "CSRF_FAILED")
    assert signed.status_code == 201  # counted by player, not by address
