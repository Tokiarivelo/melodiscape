"""Artist/title kept with the lyrics outcome, and `refresh` bypassing the cache."""

from pathlib import Path

from music_world.analysis.application.lyrics_finder import LyricsFinder
from music_world.analysis.application.use_cases.search_lyrics import query_key, save_query
from music_world.analysis.domain.lyrics import LyricLine


class _Store:
    def __init__(self) -> None:
        self.data: dict[str, bytes] = {}

    async def put_file(self, key: str, path: Path, content_type: str) -> None: ...
    async def put_bytes(self, key: str, data: bytes, content_type: str) -> None:
        self.data[key] = data

    async def get_bytes(self, key: str) -> bytes | None:
        return self.data.get(key)

    async def get_file(self, key: str, dest: Path) -> bool:
        return False

    async def exists(self, key: str) -> bool:
        return key in self.data


class _Voice:
    def __init__(self) -> None:
        self.calls = 0

    async def transcribe(self, vocals: Path, duration_sec: float) -> list[LyricLine]:
        self.calls += 1
        return [LyricLine(1.0, 3.0, "hello again")]


class _Catalog:
    async def find(self, artist: str, title: str, duration_sec: float) -> None:
        return None

    async def identify(self, heard: object, duration_sec: float) -> tuple[str, str]:
        return "Found Artist", "Found Title"


HASH = "sha256:" + "a" * 64


async def test_track_is_identified_from_the_lyrics_and_refresh_transcribes_again(tmp_path: Path) -> None:
    store, voice = _Store(), _Voice()
    finder = LyricsFinder(store, _Catalog(), None, voice)  # type: ignore[arg-type]
    lines, source = await finder.find(HASH, tmp_path / "a", tmp_path / "v", 60.0)
    assert source == "whisper" and len(lines) == 1
    assert await finder.track(HASH) == ("Found Artist", "Found Title")
    await finder.find(HASH, tmp_path / "a", tmp_path / "v", 60.0)
    assert voice.calls == 1  # a cached outcome is reused
    await finder.find(HASH, tmp_path / "a", tmp_path / "v", 60.0, refresh=True)
    assert voice.calls == 2


async def test_typed_name_is_the_track_and_survives_a_refresh_request(tmp_path: Path) -> None:
    store = _Store()
    finder = LyricsFinder(store, _Catalog(), None, _Voice())  # type: ignore[arg-type]
    await finder.find(HASH, tmp_path / "a", tmp_path / "v", 60.0, "Typed", "Song")
    assert await finder.track(HASH) == ("Typed", "Song")
    await save_query(store, HASH, "Typed", "Song")  # type: ignore[arg-type]
    await save_query(store, HASH, None, None, refresh=True)  # type: ignore[arg-type]
    assert b'"artist": "Typed"' in store.data[query_key(HASH)] and b'"refresh": true' in store.data[query_key(HASH)]
