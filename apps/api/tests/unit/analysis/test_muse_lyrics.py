"""Muse Voice lyrics client, the transcriber chain and the sung-span fallback (no network, no model)."""

from pathlib import Path

import httpx
import numpy as np
import pytest
import soundfile as sf

from music_world.analysis.domain.lyrics import LyricLine
from music_world.analysis.infrastructure.chained_lyrics import ChainedLyricsTranscriber
from music_world.analysis.infrastructure.muse_lyrics import MuseVoiceLyricsTranscriber, lines_from_turns
from music_world.analysis.infrastructure.whisper_lyrics import SUNG_MARK, sung_spans

RATE = 16_000


def _stem(path: Path, spans: list[tuple[float, float]], total: float = 20.0) -> Path:
    samples = np.zeros(int(total * RATE), dtype=np.float32)
    t = np.arange(samples.size) / RATE
    for start, end in spans:
        mask = (t >= start) & (t < end)
        samples[mask] = 0.3 * np.sin(2 * np.pi * 220 * t[mask])
    sf.write(str(path), samples, RATE)
    return path


class _Fixed:
    def __init__(self, lines: list[LyricLine], source: str | None = None) -> None:
        self._lines = lines
        if source:
            self.source = source

    async def transcribe(self, vocals: Path, duration_sec: float) -> list[LyricLine]:
        return self._lines


def test_turns_become_lines_in_song_time() -> None:
    turns = [{"startMs": 1500, "endMs": 4000, "transcript": "hello"}, {"bad": 1}]
    assert lines_from_turns(turns, 480.0) == [LyricLine(481.5, 484.0, "hello")]


@pytest.mark.asyncio
async def test_muse_posts_wav_and_maps_turns(tmp_path: Path) -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"], seen["auth"], seen["body"] = request.url.path, request.headers["authorization"], request.content
        turns = [{"turnId": 1, "startMs": 2000, "endMs": 5000, "transcript": "la la la"}]
        return httpx.Response(200, json={"transcript": "la la la", "turns": turns})

    client = MuseVoiceLyricsTranscriber("k", transport=httpx.MockTransport(handler), backoff_sec=0)
    lines = await client.transcribe(_stem(tmp_path / "v.wav", [(2, 5)]), 20.0)
    assert lines == [LyricLine(2.0, 5.0, "la la la")]
    assert seen["url"] == "/v1/asr/transcribe" or str(seen["url"]).endswith("/asr/transcribe")
    assert seen["auth"] == "Bearer k"
    body = seen["body"]
    assert isinstance(body, bytes) and b"ENDPOINTING" in body and b"RIFF" in body


@pytest.mark.asyncio
async def test_muse_retries_then_returns_empty_on_failure(tmp_path: Path) -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500)

    client = MuseVoiceLyricsTranscriber("k", transport=httpx.MockTransport(handler), backoff_sec=0)
    assert await client.transcribe(_stem(tmp_path / "v.wav", [(2, 5)]), 20.0) == []
    assert len(calls) == 3


@pytest.mark.asyncio
async def test_muse_skips_silent_stem(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("a silent stem must not reach the API")

    client = MuseVoiceLyricsTranscriber("k", transport=httpx.MockTransport(handler))
    assert await client.transcribe(_stem(tmp_path / "v.wav", []), 20.0) == []


@pytest.mark.asyncio
async def test_chain_falls_back_in_order_and_reports_source(tmp_path: Path) -> None:
    stem = _stem(tmp_path / "v.wav", [(2, 8)])
    words = [LyricLine(1.0, 2.0, "words")]
    chain = ChainedLyricsTranscriber([_Fixed([], "muse-voice"), _Fixed(words)])
    assert await chain.transcribe_sourced(stem, 20.0) == (words, "whisper")
    first = ChainedLyricsTranscriber([_Fixed(words, "muse-voice"), _Fixed([])])
    assert await first.transcribe_sourced(stem, 20.0) == (words, "muse-voice")


@pytest.mark.asyncio
async def test_sung_stem_without_words_gets_note_lines(tmp_path: Path) -> None:
    stem = _stem(tmp_path / "v.wav", [(2, 8), (12, 15)])
    lines, source = await ChainedLyricsTranscriber([_Fixed([])]).transcribe_sourced(stem, 20.0)
    assert source == "whisper" and [line.text for line in lines] == [SUNG_MARK, SUNG_MARK]
    assert lines[0].start == pytest.approx(2.0, abs=0.1) and lines[1].end == pytest.approx(15.0, abs=0.1)
    silent = _stem(tmp_path / "s.wav", [])
    assert await ChainedLyricsTranscriber([_Fixed([])]).transcribe_sourced(silent, 20.0) == ([], "none")


def test_sung_spans_bridge_short_gaps_and_drop_blips() -> None:
    samples = np.zeros(10 * RATE, dtype=np.float32)
    samples[RATE : 3 * RATE] = 0.3
    samples[int(3.8 * RATE) : 5 * RATE] = 0.3  # 0.8 s gap: bridged
    samples[8 * RATE : int(8.3 * RATE)] = 0.3  # 0.3 s blip: dropped
    spans = sung_spans(samples, RATE)
    assert len(spans) == 1 and spans[0][0] == pytest.approx(1.0, abs=0.1) and spans[0][1] == pytest.approx(5.0, abs=0.1)
