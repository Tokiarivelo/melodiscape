"""Lyrics of a song with no user .lrc: the online catalog first, then speech recognition (Muse Voice, then Whisper).

Shared by the analysis pipeline and the on-demand "search lyrics" job. The outcome is cached with the work files, so
asking again neither queries the catalog nor transcribes again. The text is never logged.
"""

import json
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Any

from music_world.analysis.application.ports import LyricsLookup, LyricsTranscriber, ObjectStore, TagReader
from music_world.analysis.domain.lyrics import (
    LyricLine,
    align_to_reference,
    fit_lyrics,
    guess_artist_title,
    is_plausible_lyrics,
    stretch_lyrics,
)

JSON_CONTENT_TYPE = "application/json"


def work_key(audio_hash: str, name: str) -> str:
    return f"work/{audio_hash.removeprefix('sha256:')}/{name}.json"


# Written at upload by the projects context (same key format): the uploaded file's name, a last-resort query.
NAME_HINT = "name-hint"


class LyricsFinder:
    def __init__(
        self, store: ObjectStore, lookup: LyricsLookup | None, tags: TagReader | None, transcriber: LyricsTranscriber
    ) -> None:
        self._store, self._lookup, self._tags, self._transcriber = store, lookup, tags, transcriber

    async def find(
        self,
        audio_hash: str,
        source: Path,
        vocals: Path,
        duration: float,
        artist: str | None = None,
        title: str | None = None,
        *,
        allow_asr: bool = True,
        refresh: bool = False,
    ) -> tuple[list[LyricLine], str]:
        """`(lines, source)` with source `lrclib`, `muse-voice`, `whisper` or `none`. `refresh` ignores the cached
        outcome and searches again (the "re-analyse lyrics" button). The artist and title found on the way are
        kept with the outcome: read them with `track`."""
        key = work_key(audio_hash, "lyrics")
        saved = None if refresh else await self._load(key)
        typed = bool(artist and title)
        # A cached "none" is final only when nothing new can change it: no typed query and no speech recognition left.
        if saved is not None and (saved["source"] != "none" or (not allow_asr and not typed)):
            return [LyricLine(**line) for line in saved["lines"]], str(saved["source"])
        track: tuple[str, str] | None = None
        instrumental = False
        reference: list[LyricLine] = []  # original text of a cover: re-timed on the voice below
        if self._lookup is not None:
            query = (artist, title) if artist and title else None
            if query is None and self._tags is not None:
                query = await self._tags.read(source)
            if query is None:
                query = await self._name_guess(audio_hash)
            track = query
            if query is not None:
                found = await self._lookup.find(query[0], query[1], duration)
                if found is not None and found.instrumental:
                    instrumental = True
                elif found is not None and found.cover and found.lines:
                    reference = list(found.lines)
                elif found is not None and is_plausible_lyrics(found.lines, duration):
                    shifted = list(found.lines)
                    if found.duration and found.duration > 0:  # another cut of the song: stretch to this audio
                        shifted = stretch_lyrics(shifted, duration / found.duration)
                    lines = fit_lyrics(shifted, duration)
                    await self._save(key, "lrclib", lines, track)
                    return lines, "lrclib"
        if instrumental or (not allow_asr and not reference):
            await self._save(key, "none", [], track)
            return [], "none"
        heard, source_name = await self._transcribe(vocals, duration)
        lines = fit_lyrics(heard, duration)
        name = source_name if lines else "none"
        if reference:
            aligned = align_to_reference(reference, lines) if lines else None
            if aligned is not None:
                lines, name = fit_lyrics(aligned.lines, duration), "lrclib"  # original text, timed on this voice
        if track is None and lines and name != "lrclib":
            track = await self._identify(lines, duration)  # no tags, no usable file name: ask the catalog by lyrics
        await self._save(key, name, lines, track)
        return lines, name

    async def track(self, audio_hash: str) -> tuple[str, str] | None:
        """`(artist, title)` found by the last search of this song, or None."""
        saved = await self._load(work_key(audio_hash, "lyrics"))
        artist, title = (saved or {}).get("artist"), (saved or {}).get("title")
        return (str(artist), str(title)) if artist and title else None

    async def _identify(self, lines: Sequence[LyricLine], duration: float) -> tuple[str, str] | None:
        identify = getattr(self._lookup, "identify", None)
        if identify is None:
            return None
        found: tuple[str, str] | None = await identify(lines, duration)
        return found

    async def _transcribe(self, vocals: Path, duration: float) -> tuple[list[LyricLine], str]:
        """Lines and their `lyricsSource`; a chained transcriber says which of its members heard the words."""
        sourced = getattr(self._transcriber, "transcribe_sourced", None)
        if sourced is not None:
            result: tuple[list[LyricLine], str] = await sourced(vocals, duration)
            return result
        return await self._transcriber.transcribe(vocals, duration), "whisper"

    async def _name_guess(self, audio_hash: str) -> tuple[str, str] | None:
        raw = await self._store.get_bytes(work_key(audio_hash, NAME_HINT))
        if raw is None:
            return None
        try:
            return guess_artist_title(str(json.loads(raw).get("name", "")))
        except (ValueError, AttributeError):
            return None

    async def _load(self, key: str) -> dict[str, Any] | None:
        raw = await self._store.get_bytes(key)
        loaded: dict[str, Any] | None = json.loads(raw) if raw is not None else None
        return loaded

    async def _save(
        self, key: str, source: str, lines: Sequence[LyricLine], track: tuple[str, str] | None = None
    ) -> None:
        payload: dict[str, Any] = {"source": source, "lines": [asdict(line) for line in lines]}
        if track is not None:
            payload["artist"], payload["title"] = track[0][:200], track[1][:200]
        await self._store.put_bytes(key, json.dumps(payload).encode(), JSON_CONTENT_TYPE)
