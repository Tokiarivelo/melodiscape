"""Gallery read from a directory: `<dir>/<generation>/manifest.json` plus the files it lists, by version.

Manifest (written by `scripts/chibi/build_gallery.py`)::

    {"number": 8, "title": "…", "date": "…", "method": "…", "rights": "…", "summary": "…",
     "versions": [{"id": "v2", "label": "…", "note": "…", "model": "boy.glb",
                   "images": [{"file": "compare.png", "caption": "…"}], "metrics": [{"label": "…", "value": "…"}]}]}

A figure whose clothes others can wear adds::

    "wear": {"file": "wear.glb", "items": [{"slot": "hat", "title": "…", "title_fr": "…"}]}

A figure with a file for the cinema mode adds ``"detail": "detail.glb"``; one with a place of its own,
``"place": "set.glb"``; one with a light version for the duels, ``"fight": "fight.glb"``
and its short moves, ``"moves": "moves.glb"``.

An original character that anyone may play a song with adds, next to ``"versions"``::

    "cast": {"version": "anim", "portrait": "portrait.webp"}

One the owner opened to the duel alone adds ``"only": "duel"`` (its full model and its detail are then never public)
and, when its title is not a name, ``"name"``.

A version's files sit in `<dir>/<generation>/<version>/`. Only files a manifest lists are ever served.
"""

import json
import logging
from pathlib import Path
from typing import Any

from music_world.chibi_gallery.domain.model import (
    WEAR_SLOTS,
    Cast,
    Generation,
    Image,
    Metric,
    Version,
    WearItem,
    is_safe_segment,
)

log = logging.getLogger(__name__)


def _text(raw: dict[str, Any], key: str, limit: int) -> str:
    value = raw.get(key, "")
    return value[:limit] if isinstance(value, str) else ""


def _yaw(raw: dict[str, Any]) -> int:
    value = raw.get("yaw", 0)
    ok = isinstance(value, int | float) and not isinstance(value, bool)
    return max(-180, min(180, int(value))) if ok else 0


def _wear_items(raw: object) -> tuple[WearItem, ...]:
    """The known slots only, one piece each."""
    rows = [r for r in raw if isinstance(r, dict) and r.get("slot") in WEAR_SLOTS] if isinstance(raw, list) else []
    by_slot = {r["slot"]: r for r in rows}
    return tuple(
        WearItem(slot, title, _text(by_slot[slot], "title_fr", 80) or title)
        for slot in WEAR_SLOTS
        if slot in by_slot and (title := _text(by_slot[slot], "title", 80))
    )


class FilesystemGalleryStore:
    def __init__(self, root: Path) -> None:
        self._root = root

    def _version(self, gen_dir: Path, raw: dict[str, Any]) -> Version | None:
        vid = raw.get("id")
        if not isinstance(vid, str) or not is_safe_segment(vid):
            return None
        folder = gen_dir / vid

        def present(name: object) -> str | None:
            ok = isinstance(name, str) and is_safe_segment(name) and (folder / name).is_file()
            return name if ok else None  # type: ignore[return-value]

        images = tuple(
            Image(name, _text(i, "caption", 120))
            for i in raw.get("images", [])
            if isinstance(i, dict) and (name := present(i.get("file")))
        )
        metrics = tuple(
            Metric(_text(m, "label", 80), _text(m, "value", 80)) for m in raw.get("metrics", []) if isinstance(m, dict)
        )
        wear = raw.get("wear")
        wear = wear if isinstance(wear, dict) else {}
        pieces = present(wear.get("file"))
        return Version(
            vid,
            _text(raw, "label", 80) or vid,
            _text(raw, "note", 600),
            present(raw.get("model")),
            _yaw(raw),
            images,
            metrics,
            pieces,
            _wear_items(wear.get("items")) if pieces else (),
            present(raw.get("detail")),
            present(raw.get("place")),
            present(raw.get("fight")),
            present(raw.get("moves")),
        )

    def _load(self, gen_dir: Path) -> Generation | None:
        try:
            raw = json.loads((gen_dir / "manifest.json").read_text(encoding="utf-8"))
            number = int(raw["number"])
        except (OSError, ValueError, KeyError, TypeError):
            log.warning("chibi gallery: unreadable manifest in %s", gen_dir.name)
            return None
        versions = tuple(v for r in raw.get("versions", []) if isinstance(r, dict) and (v := self._version(gen_dir, r)))
        return Generation(
            id=gen_dir.name,
            number=max(number, 1),
            title=_text(raw, "title", 120) or gen_dir.name,
            date=_text(raw, "date", 40),
            method=_text(raw, "method", 120),
            rights=_text(raw, "rights", 200),
            summary=_text(raw, "summary", 1200),
            files_available=any(v.model or v.images for v in versions),
            versions=versions,
            cast=self._cast(gen_dir, raw.get("cast")),
        )

    def _cast(self, gen_dir: Path, raw: object) -> Cast | None:
        if not isinstance(raw, dict):
            return None
        version, portrait = raw.get("version"), raw.get("portrait")
        if not isinstance(version, str) or not is_safe_segment(version):
            return None
        shown = isinstance(portrait, str) and is_safe_segment(portrait) and (gen_dir / version / portrait).is_file()
        name = _text(raw, "name", 120)
        return Cast(version, portrait if shown else None, duel_only=raw.get("only") == "duel", name=name or None)

    def generations(self) -> list[Generation]:
        if not self._root.is_dir():
            return []
        found = [
            g
            for d in sorted(self._root.iterdir())
            if d.is_dir() and is_safe_segment(d.name) and (g := self._load(d)) is not None
        ]
        return sorted(found, key=lambda g: (g.number, g.id))

    def file(self, generation: str, version: str, name: str) -> Path | None:
        gen_dir = self._root / generation
        if not gen_dir.is_dir():
            return None
        listed = self._load(gen_dir)
        match = next((v for v in listed.versions if v.id == version), None) if listed else None
        if match is None or name not in {
            match.model,
            match.wear,
            match.detail,
            match.place,
            match.fight,
            match.moves,
            *(i.file for i in match.images),
            listed.cast.portrait if listed and listed.cast and listed.cast.version == version else None,
        }:
            return None
        path = (gen_dir / version / name).resolve()
        return path if path.is_relative_to(self._root.resolve()) and path.is_file() else None
