"""Lyrics without an .lrc: local Whisper `small` first, Muse Voice as its fallback (owner decision 2026-12-09)."""

from music_world.analysis.infrastructure.chained_lyrics import ChainedLyricsTranscriber
from music_world.analysis.infrastructure.muse_lyrics import MuseVoiceLyricsTranscriber
from music_world.analysis.infrastructure.whisper_lyrics import WhisperLyricsTranscriber
from music_world.shared.container import _lyrics_transcriber
from music_world.shared.settings import Settings


def test_whisper_small_comes_first_and_muse_voice_is_the_fallback() -> None:
    settings = Settings(app_env="test", meta_api_key="k" * 40)  # type: ignore[arg-type]
    chain = _lyrics_transcriber(settings, enabled=True)
    assert isinstance(chain, ChainedLyricsTranscriber)
    whisper, muse = chain._transcribers
    assert isinstance(whisper, WhisperLyricsTranscriber) and whisper._model_name == "small"
    assert isinstance(muse, MuseVoiceLyricsTranscriber)


def test_without_a_meta_key_whisper_is_alone() -> None:
    chain = _lyrics_transcriber(Settings(app_env="test", meta_api_key=None), enabled=True)
    assert isinstance(chain, ChainedLyricsTranscriber)
    assert [type(t) for t in chain._transcribers] == [WhisperLyricsTranscriber]
