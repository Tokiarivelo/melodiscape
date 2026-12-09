"""Lyrics by speech recognition on the vocal stem (faster-whisper, CPU, int8). Used when the song is not found in the
online catalog and the user gave no .lrc.

Cost control: the stem is skipped when it is nearly silent (an instrumental never reaches the model); the model sees
the isolated voice only, with voice-activity filtering, greedy decoding and no conditioning on its previous text (the
cheapest setting, and the one that avoids the runaway repetitions Whisper produces on music); the language is detected
once; the model is loaded once per worker. The text is never logged.
"""

import asyncio
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
import structlog

from music_world.analysis.domain.lyrics import LyricLine, clean_asr_lines

log = structlog.get_logger(__name__)

FRAME_SEC = 0.05
ACTIVE_RMS = 0.01
MIN_ACTIVE_RATIO = 0.08  # less than 8 % of the song sung: treat as instrumental
MAX_NO_SPEECH = 0.6
MIN_AVG_LOGPROB = -1.2
RELAXED_NO_SPEECH = 0.9
RELAXED_AVG_LOGPROB = -2.5


def vocal_activity(samples: np.ndarray, sample_rate: int) -> float:
    """Share of 50 ms frames of the vocal stem whose level is above a speech floor (0 for silence)."""
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    frame = max(1, int(sample_rate * FRAME_SEC))
    count = len(samples) // frame
    if count == 0:
        return 0.0
    frames = samples[: count * frame].reshape(count, frame)
    rms = np.sqrt((frames.astype(np.float64) ** 2).mean(axis=1))
    return float((rms > ACTIVE_RMS).mean())


class WhisperLyricsTranscriber:
    def __init__(self, model: str = "base", language: str | None = None) -> None:
        self._model_name, self._language = model, language
        self._model: Any = None

    def _load(self) -> Any:
        if self._model is None:
            from faster_whisper import WhisperModel  # type: ignore[import-untyped]  # heavy, worker only

            self._model = WhisperModel(self._model_name, device="cpu", compute_type="int8")
        return self._model

    async def transcribe(self, vocals: Path, duration_sec: float) -> list[LyricLine]:
        return await asyncio.to_thread(self._run, vocals, duration_sec)

    def _run(self, vocals: Path, duration_sec: float) -> list[LyricLine]:
        samples, rate = sf.read(str(vocals), dtype="float32", always_2d=False)
        activity = vocal_activity(samples, rate)
        if activity < MIN_ACTIVE_RATIO:
            log.info("analysis.lyrics_skipped", reason="no_vocals", activity=round(activity, 3))
            return []
        # Strict pass first; a voiced stem that gives nothing is retried once without voice-activity filtering and
        # with looser confidence limits (sung voices are often rejected as "no speech").
        for strict in (True, False):
            kept = self._decode(vocals, duration_sec, strict)
            if kept:
                return kept
        return []

    def _decode(self, vocals: Path, duration_sec: float, strict: bool) -> list[LyricLine]:
        no_speech, logprob = (MAX_NO_SPEECH, MIN_AVG_LOGPROB) if strict else (RELAXED_NO_SPEECH, RELAXED_AVG_LOGPROB)
        try:
            segments, info = self._load().transcribe(
                str(vocals),
                language=self._language,
                beam_size=1,
                condition_on_previous_text=False,
                vad_filter=strict,
                word_timestamps=False,
            )
            lines = [
                LyricLine(float(s.start), float(s.end), str(s.text))
                for s in segments
                if s.no_speech_prob <= no_speech and s.avg_logprob >= logprob and s.start <= duration_sec
            ]
        except Exception as error:  # a missing model download or a runtime failure must not fail the analysis
            log.warning("analysis.lyrics_asr_failed", error=type(error).__name__)
            return []
        kept = clean_asr_lines(lines)
        log.info("analysis.lyrics_asr", lines=len(kept), strict=strict, language=getattr(info, "language", None))
        return kept


MIN_SPAN_SEC = 1.0
MERGE_GAP_SEC = 1.5
SUNG_MARK = "♪"


def sung_spans(samples: np.ndarray, sample_rate: int) -> list[tuple[float, float]]:
    """`(start, end)` seconds where the vocal stem is audible: gaps under `MERGE_GAP_SEC` are bridged and spans
    under `MIN_SPAN_SEC` are dropped."""
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    frame = max(1, int(sample_rate * FRAME_SEC))
    count = len(samples) // frame
    if count == 0:
        return []
    rms = np.sqrt((samples[: count * frame].reshape(count, frame).astype(np.float64) ** 2).mean(axis=1))
    spans: list[tuple[float, float]] = []
    for index in np.flatnonzero(rms > ACTIVE_RMS):
        start, end = float(index) * FRAME_SEC, float(index + 1) * FRAME_SEC
        if spans and start - spans[-1][1] <= MERGE_GAP_SEC:
            spans[-1] = (spans[-1][0], end)
        else:
            spans.append((start, end))
    return [span for span in spans if span[1] - span[0] >= MIN_SPAN_SEC]


def sung_mark_lines(vocals: Path, duration_sec: float) -> list[LyricLine]:
    """Last resort for a song that has a voice but no recognisable words (vocalise, unknown language): one `♪` line
    per sung span, so the lyric track still follows the voice on the timeline."""
    samples, rate = sf.read(str(vocals), dtype="float32", always_2d=False)
    if vocal_activity(samples, rate) < MIN_ACTIVE_RATIO:
        return []
    return [
        LyricLine(start, min(end, duration_sec), SUNG_MARK)
        for start, end in sung_spans(samples, rate)
        if start <= duration_sec
    ]
