import pytest

from vocalis_analyzer.core.model import (
    AnalysisSettings,
    F0Track,
    Note,
    Project,
    TimeSignature,
)


def test_note_duration():
    note = Note(start=1.0, end=1.5, pitch=60)
    assert note.duration == pytest.approx(0.5)


@pytest.mark.parametrize(
    "start, end, pitch, confidence",
    [
        (-0.1, 1.0, 60, 1.0),  # negative start
        (1.0, 1.0, 60, 1.0),  # zero length
        (1.0, 0.5, 60, 1.0),  # end before start
        (0.0, 1.0, 128, 1.0),  # pitch too high
        (0.0, 1.0, -1, 1.0),  # pitch too low
        (0.0, 1.0, 60, 1.5),  # confidence out of range
    ],
)
def test_invalid_note_rejected(start, end, pitch, confidence):
    with pytest.raises(ValueError):
        Note(start=start, end=end, pitch=pitch, confidence=confidence)


NAN, INF = float("nan"), float("inf")


@pytest.mark.parametrize(
    "changes",
    [
        {"start": NAN},
        {"end": NAN},
        {"end": INF},
        {"pitch": 60.0},
        {"pitch": 60.5},
        {"lyric": None},
        {"lyric": 5},
    ],
)
def test_note_rejects_values_that_break_drawing_or_export(changes):
    values = {"start": 0.0, "end": 1.0, "pitch": 60} | changes
    with pytest.raises(ValueError):
        Note(**values)


def test_f0_track_rejects_text():
    with pytest.raises(ValueError):
        F0Track(times=[0.0], frequencies=["220"], confidence=[0.9])


def test_f0_track_length_mismatch_rejected():
    with pytest.raises(ValueError):
        F0Track(times=[0.0, 0.01], frequencies=[220.0], confidence=[0.9, 0.9])


def test_f0_track_allows_unvoiced_frames():
    track = F0Track(times=[0.0, 0.01], frequencies=[220.0, None], confidence=[0.9, 0.1])
    assert track.frequencies[1] is None


@pytest.mark.parametrize(
    "numerator, denominator", [(0, 4), (4, 3), (3, 0), (4.5, 4), (4, 4.0)]
)
def test_invalid_time_signature_rejected(numerator, denominator):
    with pytest.raises(ValueError):
        TimeSignature(numerator, denominator)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"fmin_hz": 500.0, "fmax_hz": 100.0},
        {"voicing_threshold": 1.5},
        {"min_note_length": 0.0},
        {"smoothing": 0},
    ],
)
def test_invalid_settings_rejected(kwargs):
    with pytest.raises(ValueError):
        AnalysisSettings(**kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"tempo_bpm": 0},
        {"tempo_bpm": NAN},
        {"tempo_bpm": INF},
        {"first_beat_offset": -1.0},
        {"first_beat_offset": NAN},
        {"first_beat_offset": INF},
    ],
)
def test_invalid_project_rejected(kwargs):
    with pytest.raises(ValueError):
        Project(**kwargs)


def test_seconds_to_ticks_at_120_bpm():
    project = Project(tempo_bpm=120.0)
    # 120 BPM -> 2 beats per second -> 960 ticks per second
    assert project.seconds_to_ticks(1.0) == 960


def test_seconds_to_ticks_respects_first_beat_offset():
    project = Project(tempo_bpm=120.0, first_beat_offset=0.5)
    assert project.seconds_to_ticks(0.5) == 0
    assert project.seconds_to_ticks(0.25) < 0  # before beat 1


def test_ticks_seconds_round_trip():
    project = Project(tempo_bpm=93.0, first_beat_offset=0.37)
    for ticks in (0, 1, 480, 12345):
        assert project.seconds_to_ticks(project.ticks_to_seconds(ticks)) == ticks
