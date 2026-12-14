"""Ports of the chibi gallery."""

from pathlib import Path
from typing import Protocol

from music_world.chibi_gallery.domain.model import Generation


class GalleryStore(Protocol):
    def generations(self) -> list[Generation]:
        """Every generation, oldest first; an unreadable manifest is skipped."""
        ...

    def file(self, generation: str, version: str, name: str) -> Path | None:
        """The file a manifest lists for this version, or None (unknown, unlisted or missing)."""
        ...
