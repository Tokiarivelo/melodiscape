"""On-demand lyrics search for an analysed project (the "Search lyrics" button): the online catalog first, then speech
recognition on the vocal stem, then the analysis is updated so the lyrics are mapped to the song's timeline."""

import json
import tempfile
from pathlib import Path

import structlog

from music_world.analysis.application.lyrics_finder import LyricsFinder
from music_world.analysis.application.ports import AnalysisRepository, ObjectStore, ProjectAudioSource
from music_world.analysis.application.use_cases.analyze_audio import stem_key
from music_world.analysis.domain.errors import AnalysisNotReadyError
from music_world.schemas.analysis import AnalysisResult

_ROUND = 4
_MAX_FIELD = 200
log = structlog.get_logger(__name__)


def query_key(audio_hash: str) -> str:
    """Where the artist and title typed by the listener wait for the job (the file may carry no tags)."""
    return f"work/{audio_hash.removeprefix('sha256:')}/lyrics-query.json"


async def save_query(
    store: ObjectStore, audio_hash: str, artist: str | None, title: str | None, *, refresh: bool = False
) -> None:
    """Keeps what the listener typed (a name typed earlier survives a re-analysis without a name) and whether the next
    job must ignore the cached outcome (`refresh`, consumed by the job)."""
    kept_artist, kept_title = (artist, title) if artist and title else await _read_names(store, audio_hash)
    body = json.dumps(
        {
            "artist": (kept_artist or "").strip()[:_MAX_FIELD],
            "title": (kept_title or "").strip()[:_MAX_FIELD],
            "refresh": refresh,
        }
    )
    await store.put_bytes(query_key(audio_hash), body.encode(), "application/json")


async def _read_names(store: ObjectStore, audio_hash: str) -> tuple[str | None, str | None]:
    raw = await store.get_bytes(query_key(audio_hash))
    try:
        data = json.loads(raw) if raw is not None else {}
        artist, title = str(data.get("artist", "")).strip(), str(data.get("title", "")).strip()
    except (ValueError, AttributeError):
        return None, None
    return (artist, title) if artist and title else (None, None)


class SearchLyrics:
    def __init__(
        self, projects: ProjectAudioSource, repo: AnalysisRepository, store: ObjectStore, finder: LyricsFinder
    ) -> None:
        self._projects, self._repo, self._store, self._finder = projects, repo, store, finder

    async def execute(self, project_id: str) -> int:
        """Number of lyric lines now in the analysis (0 when nothing was found: the analysis is left unchanged)."""
        audio = await self._projects.get(project_id)
        result = await self._repo.get(audio.audio_hash)
        if result is None:
            raise AnalysisNotReadyError("the analysis is not ready yet")
        artist, title = await _read_names(self._store, audio.audio_hash)
        refresh = await self._take_refresh(audio.audio_hash, artist, title)
        with tempfile.TemporaryDirectory(prefix="mw-lyrics-") as tmp:
            source, vocals = Path(tmp) / "source", Path(tmp) / "vocals.flac"
            await self._store.get_file(audio.audio_key, source)
            # Without the vocal stem the online catalog can still answer; only speech recognition needs it.
            has_vocals = await self._store.get_file(stem_key(audio.audio_hash, "vocals"), vocals)
            lines, name = await self._finder.find(
                audio.audio_hash,
                source,
                vocals,
                result.duration_sec,
                artist,
                title,
                allow_asr=has_vocals,
                refresh=refresh,
            )
        log.info("analysis.lyrics_search", source=name, lines=len(lines), vocals=has_vocals, typed=artist is not None)
        track = await self._finder.track(audio.audio_hash)
        if not lines and (track is None or track == (result.artist, result.title)):
            return 0
        doc = result.model_dump(mode="json", by_alias=True)
        if track is not None:
            doc["artist"], doc["title"] = track
        if not lines:  # a song name was found, the lyrics stay as they were
            await self._repo.save(AnalysisResult.model_validate(doc))
            return 0
        doc["lyrics"] = [
            {
                "start": round(line.start, _ROUND),
                "end": round(min(line.end, result.duration_sec), _ROUND),
                "text": line.text[:500],
            }
            for line in sorted(lines, key=lambda line: line.start)
        ]
        doc["lyricsSource"] = name
        await self._repo.save(AnalysisResult.model_validate(doc))
        return len(lines)

    async def _take_refresh(self, audio_hash: str, artist: str | None, title: str | None) -> bool:
        """True once per request: the flag is cleared so a later plain search may use the cache again."""
        raw = await self._store.get_bytes(query_key(audio_hash))
        try:
            refresh = bool(json.loads(raw).get("refresh")) if raw is not None else False
        except (ValueError, AttributeError):
            return False
        if refresh:
            await save_query(self._store, audio_hash, artist, title)
        return refresh
