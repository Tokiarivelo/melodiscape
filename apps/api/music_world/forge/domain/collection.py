"""Forge collection (spec 18 task 9.2): the objects a user kept after a song, newest first, bounded per user."""

from dataclasses import dataclass
from datetime import datetime

MAX_PER_USER = 100


@dataclass(frozen=True)
class ForgedObjectRecord:
    id: str
    owner_id: str
    object_id: str
    family: str
    title: str
    rim: str
    block_material: str
    seed: int
    song_id: str | None
    song_title: str
    created_at: datetime
