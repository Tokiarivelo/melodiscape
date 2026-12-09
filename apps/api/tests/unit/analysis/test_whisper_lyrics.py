"""Whisper lyrics: the audio is handed over as a 16 kHz array, and a sung voice is not mistaken for silence."""

import numpy as np

from music_world.analysis.infrastructure.whisper_lyrics import (
    MAX_NO_SPEECH,
    MIN_AVG_LOGPROB,
    WHISPER_RATE,
    is_sung_text,
    whisper_input,
)


def test_whisper_input_is_mono_float32_at_16_khz() -> None:
    stereo = np.zeros((44_100, 2), dtype=np.float32)
    audio = whisper_input(stereo, 44_100)
    assert audio.ndim == 1 and audio.dtype == np.float32 and abs(len(audio) - WHISPER_RATE) <= 1
    assert len(whisper_input(np.zeros(16_000, dtype=np.float32), WHISPER_RATE)) == 16_000


def test_a_confident_sung_line_is_kept_even_with_a_high_no_speech_probability() -> None:
    assert is_sung_text(0.87, -0.79, MAX_NO_SPEECH, MIN_AVG_LOGPROB)  # chorus of a pop song, words right
    assert not is_sung_text(0.9, -1.1, MAX_NO_SPEECH, MIN_AVG_LOGPROB)  # silence: no speech and doubtful words
    assert not is_sung_text(0.1, -1.5, MAX_NO_SPEECH, MIN_AVG_LOGPROB)  # unlikely words
