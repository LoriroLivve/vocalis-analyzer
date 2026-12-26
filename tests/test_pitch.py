from pathlib import Path

import numpy as np
import pytest

from vocalis_analyzer.core.audio import Audio
from vocalis_analyzer.core.model import AnalysisSettings
from vocalis_analyzer.core.pitch import (
    ANALYSIS_SAMPLE_RATE,
    HOP_LENGTH,
    AnalysisError,
    extract_f0,
)


def make_audio(samples, sample_rate=22050):
    return Audio(
        samples=np.asarray(samples, dtype=np.float32),
        sample_rate=sample_rate,
        path=Path("test.wav"),
    )


def voiced(track):
    return [f for f in track.frequencies if f is not None]


def test_detects_steady_tone(make_sine):
    track = extract_f0(make_audio(make_sine(220, 1.0)), AnalysisSettings())
    freqs = voiced(track)
    assert len(freqs) > 0.8 * len(track.frequencies)
    assert np.median(freqs) == pytest.approx(220, rel=0.02)


def test_resamples_other_sample_rates():
    sr = 44100
    t = np.arange(sr) / sr
    samples = 0.5 * np.sin(2 * np.pi * 330 * t)
    track = extract_f0(make_audio(samples, sr), AnalysisSettings())
    assert np.median(voiced(track)) == pytest.approx(330, rel=0.02)


def test_follows_pitch_change(make_sine):
    samples = np.concatenate([make_sine(220, 1.0), make_sine(330, 1.0)])
    track = extract_f0(make_audio(samples), AnalysisSettings())
    pairs = list(zip(track.times, track.frequencies, strict=True))
    first = [f for t, f in pairs if 0.2 < t < 0.8 and f is not None]
    second = [f for t, f in pairs if 1.2 < t < 1.8 and f is not None]
    assert np.median(first) == pytest.approx(220, rel=0.02)
    assert np.median(second) == pytest.approx(330, rel=0.02)


def test_frame_times_are_regular(make_sine):
    track = extract_f0(make_audio(make_sine(220, 0.5)), AnalysisSettings())
    assert len(track.times) == len(track.frequencies) == len(track.confidence)
    assert np.allclose(np.diff(track.times), HOP_LENGTH / ANALYSIS_SAMPLE_RATE)


def test_chunked_matches_unchunked(make_sine):
    samples = np.concatenate([make_sine(220, 1.0), make_sine(330, 1.0)])
    audio = make_audio(samples)
    whole = extract_f0(audio, AnalysisSettings(), chunk_seconds=100)
    chunked = extract_f0(audio, AnalysisSettings(), chunk_seconds=0.3)
    assert len(whole.times) == len(chunked.times)

    a = np.array(whole.frequencies, dtype=float)  # None becomes NaN
    b = np.array(chunked.frequencies, dtype=float)
    times = np.array(whole.times)
    away_from_change = np.abs(times - 1.0) > 0.1
    both = np.isfinite(a) & np.isfinite(b) & away_from_change
    assert both.sum() > 0.7 * len(a)
    np.testing.assert_allclose(a[both], b[both], rtol=0.01)


def test_progress_is_reported(make_sine):
    calls = []
    extract_f0(
        make_audio(make_sine(220, 1.0)),
        AnalysisSettings(),
        progress=calls.append,
        chunk_seconds=0.3,
    )
    assert len(calls) >= 3
    assert calls == sorted(calls)
    assert calls[-1] == pytest.approx(1.0)


def test_zero_threshold_marks_every_frame_voiced(make_sine):
    track = extract_f0(
        make_audio(make_sine(220, 1.0)), AnalysisSettings(voicing_threshold=0.0)
    )
    assert all(f is not None for f in track.frequencies)


def test_silent_audio_rejected():
    with pytest.raises(AnalysisError, match="silent"):
        extract_f0(make_audio(np.zeros(22050)), AnalysisSettings())


def test_too_short_audio_rejected(make_sine):
    with pytest.raises(AnalysisError, match="too short"):
        extract_f0(make_audio(make_sine(220, 0.1)), AnalysisSettings())
