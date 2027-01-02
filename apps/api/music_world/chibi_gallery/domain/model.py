"""Generations and versions of the chibi gallery, and the file names it may serve."""

import re
from dataclasses import dataclass

# One path segment: letters, digits, dot, dash, underscore; no leading dot (no `..`, no hidden file).
_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
SERVED_TYPES: dict[str, str] = {
    ".glb": "model/gltf-binary",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}


# What a figure can wear, in the order the wardrobe shows it.
WEAR_SLOTS = ("hat", "hair", "top", "cape", "gloves", "bottom", "shoes", "prop_r", "prop_l")


def is_safe_segment(name: str) -> bool:
    """True for a single file or folder name the gallery may serve (never a path, never `..`)."""
    return bool(_SEGMENT.fullmatch(name)) and ".." not in name


def media_type(name: str) -> str | None:
    """The served content type, or None for an extension the gallery never serves."""
    dot = name.rfind(".")
    return SERVED_TYPES.get(name[dot:].lower()) if dot > 0 else None


@dataclass(frozen=True)
class Metric:
    label: str
    value: str


@dataclass(frozen=True)
class Image:
    file: str
    caption: str


@dataclass(frozen=True)
class WearItem:
    slot: str
    title: str
    title_fr: str


@dataclass(frozen=True)
class Version:
    id: str
    label: str
    note: str
    model: str | None
    yaw: int
    images: tuple[Image, ...]
    metrics: tuple[Metric, ...]
    wear: str | None = None
    wear_items: tuple[WearItem, ...] = ()
    detail: str | None = None
    place: str | None = None
    fight: str | None = None
    moves: str | None = None


@dataclass(frozen=True)
class Cast:
    """What anyone may see of a character: one version and its portrait."""

    version: str
    portrait: str | None = None
    # Only a fighter of the duel: its light version, its moves, its place. No song; its full model stays private.
    duel_only: bool = False
    # The name the public reads, when the title of the generation is not one.
    name: str | None = None


@dataclass(frozen=True)
class Generation:
    id: str
    number: int
    title: str
    date: str
    method: str
    rights: str
    summary: str
    files_available: bool
    versions: tuple[Version, ...]
    # Set by hand in the manifest: an original character, or a figure the owner opened to the duel (`duel_only`).
    cast: Cast | None = None

    @property
    def cast_version(self) -> Version | None:
        """The public version, when it can be shown."""
        found = next((v for v in self.versions if self.cast and v.id == self.cast.version), None)
        return found if found and found.model else None
