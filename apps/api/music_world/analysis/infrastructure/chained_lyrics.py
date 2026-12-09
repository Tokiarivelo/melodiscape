"""Lyrics transcribers tried in order (local Whisper, then Muse Voice): the first one that hears words wins. When none
does but the vocal stem is clearly sung, one `♪` line per sung span keeps the lyric track alive on the timeline."""

import asyncio
from collections.abc import Sequence
from pathlib import Path

from music_world.analysis.application.ports import LyricsTranscriber
from music_world.analysis.domain.lyrics import LyricLine
from music_world.analysis.infrastructure.whisper_lyrics import sung_mark_lines

DEFAULT_SOURCE = "whisper"


class ChainedLyricsTranscriber:
    def __init__(self, transcribers: Sequence[LyricsTranscriber], *, mark_sung: bool = True) -> None:
        self._transcribers, self._mark_sung = tuple(transcribers), mark_sung

    async def transcribe(self, vocals: Path, duration_sec: float) -> list[LyricLine]:
        return (await self.transcribe_sourced(vocals, duration_sec))[0]

    async def transcribe_sourced(self, vocals: Path, duration_sec: float) -> tuple[list[LyricLine], str]:
        """`(lines, source)`; the source is the `lyricsSource` of the transcriber that produced the lines."""
        for transcriber in self._transcribers:
            lines = await transcriber.transcribe(vocals, duration_sec)
            if lines:
                return lines, str(getattr(transcriber, "source", DEFAULT_SOURCE))
        if self._mark_sung:
            marks = await asyncio.to_thread(sung_mark_lines, vocals, duration_sec)
            if marks:
                return marks, DEFAULT_SOURCE
        return [], "none"
