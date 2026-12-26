import pytest

from vocalis_analyzer.core.export_common import bar_ticks, notes_to_ticks
from vocalis_analyzer.core.model import Note, Project, TimeSignature


@pytest.mark.parametrize(
    "numerator, denominator, expected",
    [(4, 4, 1920), (3, 4, 1440), (6, 8, 1440), (2, 2, 1920)],
)
def test_bar_ticks(numerator, denominator, expected):
    assert bar_ticks(TimeSignature(numerator, denominator)) == expected


def test_basic_conversion_at_120_bpm():
    project = Project(tempo_bpm=120.0, notes=[Note(0.0, 0.5, 60, lyric="ら")])
    [note] = notes_to_ticks(project)
    assert (note.start, note.length, note.pitch, note.lyric) == (0, 480, 60, "ら")


def test_notes_sorted_by_start():
    project = Project(notes=[Note(1.0, 1.5, 64), Note(0.0, 0.5, 60)])
    assert [n.pitch for n in notes_to_ticks(project)] == [60, 64]


def test_pickup_notes_shifted_by_whole_bar():
    # beat 1 is at 1.0 s, so the first note (0.5 s) is one beat early
    project = Project(
        tempo_bpm=120.0,
        first_beat_offset=1.0,
        notes=[Note(0.5, 1.0, 60), Note(1.0, 1.5, 62)],
    )
    ticks = notes_to_ticks(project)
    assert [(n.start, n.length) for n in ticks] == [(1440, 480), (1920, 480)]


def test_overlapping_notes_trimmed():
    project = Project(notes=[Note(0.0, 1.0, 60), Note(0.5, 1.0, 64)])
    ticks = notes_to_ticks(project)
    assert [(n.start, n.length, n.pitch) for n in ticks] == [
        (0, 480, 60),
        (480, 480, 64),
    ]


def test_empty_project_gives_no_notes():
    assert notes_to_ticks(Project()) == []
