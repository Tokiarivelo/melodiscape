"""Our own relay (`coturn`, service `turn` of the Compose stack): who may use it, and until when.

The relay and the API share one secret and never talk to each other: a user name carries the time at which it dies, and
its password is the signature of that name (`use-auth-secret`, draft-uberti-behave-turn-rest-00).
"""

import base64
import hashlib
import hmac
from datetime import datetime

from music_world.duels.domain.room import IceServer

TURN_PORT = 3478


class Coturn:
    def __init__(self, host: str | None, secret: str | None) -> None:
        self._host, self._secret = host, secret

    async def servers(self, room_id: str, until: datetime) -> tuple[IceServer, ...]:
        if not self._host or not self._secret:
            return ()
        username = f"{int(until.timestamp())}:{room_id}"
        signature = hmac.new(self._secret.encode(), username.encode(), hashlib.sha1).digest()
        at = f"{self._host}:{TURN_PORT}"
        return (
            IceServer((f"stun:{at}",)),
            # TCP for the networks that let no UDP out.
            IceServer(
                (f"turn:{at}?transport=udp", f"turn:{at}?transport=tcp"),
                username,
                base64.b64encode(signature).decode(),
            ),
        )
