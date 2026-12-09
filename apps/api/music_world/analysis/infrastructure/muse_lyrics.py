"""Lyrics by Muse Voice Transcribe on the vocal stem (`POST /v1/asr/transcribe`, multipart, verified 2026-12-09 against
https://dev.meta.ai/docs/speech-to-text).

The endpoint takes a mono 16-bit PCM WAV (≤ 10 min, ≤ 32 MB) and, in ENDPOINTING mode, returns speech turns with
`startMs` / `endMs` relative to the clip: each turn becomes one lyric line, shifted back to song time (the clip start).
A silent stem never reaches the API (cost); any failure returns [] so the caller falls back to local recognition.
The key, the audio and the text are never logged.
"""

import asyncio
import io
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import httpx
import numpy as np
import soundfile as sf
import structlog

from music_world.analysis.domain.lyrics import LyricLine, clean_asr_lines
from music_world.analysis.infrastructure.whisper_lyrics import MIN_ACTIVE_RATIO, vocal_activity

log = structlog.get_logger(__name__)

SAMPLE_RATE = 16_000
CLIP_SEC = 480.0  # API limit is 10 minutes; analysed audio is at most 5, longer stems are cut in clips
TIMEOUT_SEC = 120.0
RETRY_STATUSES = frozenset({429, 500, 502, 503})
BACKOFF_SEC = 1.0
ATTEMPTS = 3
MS = 1000.0


def mono_16k(samples: np.ndarray, rate: int) -> np.ndarray:
    """Mono float32 at 16 kHz (linear interpolation: enough for speech recognition)."""
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    if rate != SAMPLE_RATE and len(samples) > 1:
        target = int(round(len(samples) * SAMPLE_RATE / rate))
        samples = np.interp(np.linspace(0, len(samples) - 1, target), np.arange(len(samples)), samples)
    return np.asarray(samples, dtype=np.float32)


def wav_bytes(samples: np.ndarray) -> bytes:
    buffer = io.BytesIO()
    sf.write(buffer, samples, SAMPLE_RATE, format="WAV", subtype="PCM_16")
    return buffer.getvalue()


def lines_from_turns(turns: Sequence[dict[str, Any]], offset_sec: float) -> list[LyricLine]:
    """API turns (milliseconds in the clip) → lyric lines in song time; malformed turns are dropped."""
    lines: list[LyricLine] = []
    for turn in turns:
        try:
            start, end, text = float(turn["startMs"]) / MS, float(turn["endMs"]) / MS, str(turn["transcript"])
        except (KeyError, TypeError, ValueError):
            continue
        lines.append(LyricLine(offset_sec + start, offset_sec + max(start, end), text))
    return lines


class MuseVoiceLyricsTranscriber:
    source = "muse-voice"

    def __init__(
        self,
        api_key: str,
        model: str = "muse-voice-transcribe-1.0",
        base_url: str = "https://api.meta.ai/v1",
        language: str | None = None,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        backoff_sec: float = BACKOFF_SEC,
    ) -> None:
        if not api_key:
            raise ValueError("META_API_KEY is empty")
        self._model, self._language, self._backoff = model, language, backoff_sec
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=TIMEOUT_SEC,
            transport=transport,
        )

    async def transcribe(self, vocals: Path, duration_sec: float) -> list[LyricLine]:
        samples, rate = await asyncio.to_thread(sf.read, str(vocals), dtype="float32", always_2d=False)
        if vocal_activity(samples, rate) < MIN_ACTIVE_RATIO:
            log.info("analysis.lyrics_skipped", reason="no_vocals", provider="muse")
            return []
        mono = mono_16k(samples, rate)
        clip = int(CLIP_SEC * SAMPLE_RATE)
        lines: list[LyricLine] = []
        try:
            for begin in range(0, len(mono), clip):
                if begin / SAMPLE_RATE > duration_sec:
                    break
                turns = await self._turns(wav_bytes(mono[begin : begin + clip]))
                lines.extend(lines_from_turns(turns, begin / SAMPLE_RATE))
        except (httpx.HTTPError, ValueError) as error:  # the caller falls back to local recognition
            log.warning("analysis.lyrics_muse_failed", error=type(error).__name__)
            return []
        kept = clean_asr_lines(line for line in lines if line.start <= duration_sec)
        log.info("analysis.lyrics_muse", lines=len(kept))
        return kept

    async def _turns(self, wav: bytes) -> list[dict[str, Any]]:
        settings: dict[str, Any] = {"model": self._model, "audioEncoding": "WAV", "mode": "ENDPOINTING"}
        if self._language:
            settings["languageBias"] = [self._language]
        for attempt in range(ATTEMPTS):
            response = await self._client.post(
                "/asr/transcribe",
                headers={"Accept": "application/json"},
                files={
                    "request": (None, httpx.Request("POST", "http://x", json=settings).content, "application/json"),
                    "audio": ("vocals.wav", wav, "audio/wav"),
                },
            )
            if response.status_code in RETRY_STATUSES and attempt < ATTEMPTS - 1:
                await asyncio.sleep(self._backoff * 2**attempt)
                continue
            response.raise_for_status()
            body = response.json()
            turns = body.get("turns") if isinstance(body, dict) else None
            if isinstance(turns, list) and turns:
                return [t for t in turns if isinstance(t, dict)]
            text = body.get("transcript") if isinstance(body, dict) else None
            if isinstance(text, str) and text.strip():  # no turns: one line over the whole clip
                return [{"startMs": 0, "endMs": float(body.get("audioDurationMs") or 0), "transcript": text}]
            return []
        return []
