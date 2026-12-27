import numpy as np
import pytest

from vocalis_analyzer.core.model import AnalysisSettings, F0Track
from vocalis_analyzer.core.notes import (
    extract_notes,
    hz_to_midi,
    is_low_confidence,
    midi_to_name,
    name_to_midi,
)

FRAME = 0.01  # seconds per frame in hand-built tracks


def midi_to_hz(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def build_track(frames):
    """Build an F0Track from a list of (frequency_or_None, confidence) frames."""
    times = [i * FRAME for i in range(len(frames))]
    return F0Track(times, [f for f, _ in frames], [c for _, c in frames])


def steady(midi, seconds, confidence=0.9):
    """Frames of one steady pitch (midi=None for unvoiced frames)."""
    freq = None if midi is None else midi_to_hz(midi)
    return [(freq, confidence)] * round(seconds / FRAME)


def test_hz_to_midi():
    assert hz_to_midi(440.0) == pytest.approx(69)
    assert hz_to_midi(261.63) == pytest.approx(60, abs=0.01)


def test_single_steady_note():
    notes = extract_notes(build_track(steady(69, 0.5)), AnalysisSettings())
    assert len(notes) == 1
    assert notes[0].pitch == 69
    assert notes[0].start == pytest.approx(0.0)
    assert notes[0].end == pytest.approx(0.5)
    assert notes[0].confidence == pytest.approx(0.9)


def test_slightly_out_of_tune_note_rounds_to_nearest():
    notes = extract_notes(build_track(steady(69.3, 0.5)), AnalysisSettings())
    assert [n.pitch for n in notes] == [69]


def test_notes_separated_by_silence():
    frames = steady(60, 0.4) + steady(None, 0.2) + steady(64, 0.4)
    notes = extract_notes(build_track(frames), AnalysisSettings())
    assert [n.pitch for n in notes] == [60, 64]
    assert notes[1].start == pytest.approx(0.6)


def test_legato_pitch_change_splits_note():
    frames = steady(60, 0.5) + steady(64, 0.5)
    notes = extract_notes(build_track(frames), AnalysisSettings())
    assert [n.pitch for n in notes] == [60, 64]
    assert notes[0].end == pytest.approx(0.5, abs=0.02)
    assert notes[1].start == pytest.approx(0.5, abs=0.02)


def test_vibrato_stays_one_note():
    n = 100
    frames = [
        (midi_to_hz(67 + 0.3 * np.sin(2 * np.pi * 5 * i * FRAME)), 0.9)
        for i in range(n)
    ]
    notes = extract_notes(build_track(frames), AnalysisSettings())
    assert [n.pitch for n in notes] == [67]


def test_smoothing_removes_short_octave_spike():
    frames = steady(69, 0.3) + steady(81, 0.02) + steady(69, 0.3)
    smoothed = extract_notes(build_track(frames), AnalysisSettings(smoothing=5))
    raw = extract_notes(build_track(frames), AnalysisSettings(smoothing=1))
    assert [n.pitch for n in smoothed] == [69]
    # without smoothing the spike splits the note (the spike itself is too short)
    assert [n.pitch for n in raw] == [69, 69]


def test_short_notes_dropped_by_min_note_length():
    track = build_track(steady(69, 0.05))
    assert extract_notes(track, AnalysisSettings()) == []
    kept = extract_notes(track, AnalysisSettings(min_note_length=0.03))
    assert [n.pitch for n in kept] == [69]


def test_low_confidence_flag():
    notes = extract_notes(
        build_track(steady(60, 0.4, confidence=0.4) + steady(64, 0.4)),
        AnalysisSettings(),
    )
    assert [is_low_confidence(n) for n in notes] == [True, False]


@pytest.mark.parametrize(
    "frames",
    [[], steady(69, 0.01), steady(None, 1.0)],
    ids=["empty", "one-frame", "all-unvoiced"],
)
def test_no_notes_for_empty_or_unvoiced_tracks(frames):
    assert extract_notes(build_track(frames), AnalysisSettings()) == []


@pytest.mark.parametrize(
    "pitch, name",
    [
        (60, "C3"),
        (72, "C4"),
        (69, "A3"),
        (61, "C#3"),
        (48, "C2"),
        (0, "C-2"),
        (127, "G8"),
    ],
)
def test_midi_to_name_uses_vocaloid_naming(pitch, name):
    assert midi_to_name(pitch) == name


@pytest.mark.parametrize(
    "text, pitch",
    [
        ("C3", 60),
        ("c3", 60),
        ("C4", 72),
        ("A3", 69),
        ("F#2", 54),
        ("Bb3", 70),
        ("bb3", 70),
        ("60", 60),
        (" D4 ", 74),
        ("C-2", 0),
        ("G8", 127),
    ],
)
def test_name_to_midi(text, pitch):
    assert name_to_midi(text) == pitch


@pytest.mark.parametrize(
    "text", ["H4", "C", "C#", "", "abc", "128", "G9#", "G#8", "C9"]
)
def test_name_to_midi_rejects_invalid(text):
    with pytest.raises(ValueError):
        name_to_midi(text)


@pytest.mark.parametrize("pitch", [0, 45, 60, 61, 70, 127])
def test_name_round_trip(pitch):
    assert name_to_midi(midi_to_name(pitch)) == pitch
