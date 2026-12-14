"""Use cases of the chibi gallery (moderators only; the router enforces it)."""

from dataclasses import dataclass
from pathlib import Path

from music_world.chibi_gallery.application.ports import GalleryStore
from music_world.chibi_gallery.domain.model import Generation, is_safe_segment, media_type
from music_world.shared.errors import NotFoundError


class ListGenerations:
    def __init__(self, store: GalleryStore) -> None:
        self._store = store

    async def execute(self) -> list[Generation]:
        return self._store.generations()


@dataclass(frozen=True)
class GalleryFile:
    path: Path
    media_type: str


class GetGalleryFile:
    def __init__(self, store: GalleryStore) -> None:
        self._store = store

    async def execute(self, generation: str, version: str, name: str) -> GalleryFile:
        kind = media_type(name)
        if kind is None or not all(is_safe_segment(s) for s in (generation, version, name)):
            raise NotFoundError("no such file")
        path = self._store.file(generation, version, name)
        if path is None:
            raise NotFoundError("no such file")
        return GalleryFile(path, kind)
