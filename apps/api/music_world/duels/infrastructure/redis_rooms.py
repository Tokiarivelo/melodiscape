"""Rooms and lines in Redis: the two players of a room are often held by two different API workers.

Everything here has an end: a room is forgotten `ROOM_IDLE` after the last sign of life, a line `LINE_TTL_MS` after its
last beat (a worker that dies says goodbye to nobody).
"""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any

from redis.asyncio import Redis

from music_world.duels.domain.room import ROOM_IDLE, Room

LINE_TTL_MS = 45_000  # three beats
_IDLE_MS = int(ROOM_IDLE.total_seconds() * 1000)
_SUBSCRIBE_WITHIN_SEC = 5.0

# HSETNX alone would bring a closed room back to life with one player in it.
_TAKE = "if redis.call('EXISTS', KEYS[1]) == 0 then return 0 end return redis.call('HSETNX', KEYS[1], 'guest', ARGV[1])"
_STAY = """
local at = redis.call('GET', KEYS[1])
if at and at ~= ARGV[1] then return 0 end
redis.call('SET', KEYS[1], ARGV[1], 'PX', ARGV[2])
return 1
"""
_STAND = "if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) end return 0"


def _room_key(room_id: str) -> str:
    return f"duel:{room_id}"


def _line_key(room_id: str, side: int) -> str:
    return f"duel:{room_id}:line:{side}"


def _channel(room_id: str, side: int) -> str:
    return f"duel:{room_id}:letters:{side}"


class RedisRoomStore:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def add(self, room: Room) -> None:
        async with self._redis.pipeline(transaction=True) as pipe:
            pipe.hset(_room_key(room.id), mapping={"made_at": room.made_at.isoformat(), "host": room.host})
            pipe.pexpire(_room_key(room.id), _IDLE_MS)
            await pipe.execute()

    async def get(self, room_id: str) -> Room | None:
        raw: dict[bytes, bytes] = await self._redis.hgetall(_room_key(room_id))  # type: ignore[misc]
        if not raw:
            return None
        kept = {key.decode(): value.decode() for key, value in raw.items()}
        return Room(room_id, datetime.fromisoformat(kept["made_at"]), kept["host"], kept.get("guest"))

    async def take_guest_seat(self, room_id: str, sealed: str) -> bool:
        return bool(await self._redis.eval(_TAKE, 1, _room_key(room_id), sealed))  # type: ignore[misc]

    async def keep(self, room_id: str) -> None:
        await self._redis.pexpire(_room_key(room_id), _IDLE_MS)

    async def remove(self, room_id: str) -> None:
        await self._redis.delete(_room_key(room_id))


class _RedisLetters:
    def __init__(self, pubsub: Any) -> None:
        self._pubsub = pubsub

    async def next(self, within_sec: float) -> str | None:
        message = await self._pubsub.get_message(ignore_subscribe_messages=True, timeout=within_sec)
        return None if message is None else message["data"].decode()


class RedisLines:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def sit(self, room_id: str, side: int, line: str) -> None:
        await self._redis.set(_line_key(room_id, side), line, px=LINE_TTL_MS)

    async def stay(self, room_id: str, side: int, line: str) -> bool:
        key = _line_key(room_id, side)
        return bool(await self._redis.eval(_STAY, 1, key, line, str(LINE_TTL_MS)))  # type: ignore[misc]

    async def stand(self, room_id: str, side: int, line: str) -> bool:
        return bool(await self._redis.eval(_STAND, 1, _line_key(room_id, side), line))  # type: ignore[misc]

    async def line_of(self, room_id: str, side: int) -> str | None:
        line = await self._redis.get(_line_key(room_id, side))
        return None if line is None else line.decode()

    async def send(self, room_id: str, side: int, letter: str) -> None:
        await self._redis.publish(_channel(room_id, side), letter)

    @asynccontextmanager
    async def listen(self, room_id: str, side: int) -> AsyncIterator[_RedisLetters]:
        async with self._redis.pubsub() as pubsub:
            await pubsub.subscribe(_channel(room_id, side))
            # `subscribe` returns once the order is sent: only Redis's answer means that no letter is missed.
            async with asyncio.timeout(_SUBSCRIBE_WITHIN_SEC):
                while (answer := await pubsub.get_message(timeout=1.0)) is None or answer["type"] != "subscribe":
                    pass
            yield _RedisLetters(pubsub)
