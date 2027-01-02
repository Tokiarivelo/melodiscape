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


class ListCast:
    """The characters anyone may see: those a song can make, and those that only fight."""

    def __init__(self, store: GalleryStore) -> None:
        self._store = store

    async def execute(self) -> list[Generation]:
        return [g for g in self._store.generations() if g.cast_version]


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


class GetCastFile:
    """A file of a character of the cast (model, detail, place, fight version, moves, portrait); nothing else."""

    def __init__(self, store: GalleryStore) -> None:
        self._store = store
        self._get = GetGalleryFile(store)

    async def execute(self, generation: str, name: str) -> GalleryFile:
        figure = next((g for g in self._store.generations() if g.id == generation), None)
        version = figure.cast_version if figure else None
        if figure is None or figure.cast is None or version is None:
            raise NotFoundError("no such file")
        shown = {version.place, version.fight, version.moves, figure.cast.portrait}
        if not figure.cast.duel_only:
            shown |= {version.model, version.detail}
        if name not in shown:
            raise NotFoundError("no such file")
        return await self._get.execute(generation, version.id, name)
