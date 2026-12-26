import mido
import pytest

from vocalis_analyzer.core.export_common import ExportError
from vocalis_analyzer.core.midi_export import export_midi
from vocalis_analyzer.core.model import Note, Project, TimeSignature


def read_back(path):
    """Return the MidiFile and the vocal track as (absolute tick, message) pairs."""
    midi = mido.MidiFile(path, charset="utf-8")
    events, now = [], 0
    for msg in midi.tracks[1]:
        now += msg.time
        events.append((now, msg))
    return midi, events


def notes_of(events):
    """(start, length, pitch) for every note in the vocal track."""
    open_notes, notes = {}, []
    for tick, msg in events:
        if msg.type == "note_on" and msg.velocity > 0:
            open_notes[msg.note] = tick
        elif msg.type == "note_off":
            start = open_notes.pop(msg.note)
            notes.append((start, tick - start, msg.note))
    return sorted(notes)


@pytest.fixture
def project():
    return Project(
        tempo_bpm=120.0,
        notes=[Note(0.0, 0.5, 60, lyric="さ"), Note(0.5, 1.0, 62, lyric="くら")],
    )


def test_tempo_and_time_signature(tmp_path):
    path = tmp_path / "out.mid"
    export_midi(
        Project(
            tempo_bpm=101.0,
            time_signature=TimeSignature(3, 4),
            notes=[Note(0.0, 0.5, 60)],
        ),
        path,
    )
    midi, _ = read_back(path)
    assert midi.ticks_per_beat == 480
    meta = {m.type: m for m in midi.tracks[0] if m.is_meta}
    assert meta["set_tempo"].tempo == mido.bpm2tempo(101.0)
    assert (meta["time_signature"].numerator, meta["time_signature"].denominator) == (
        3,
        4,
    )


def test_notes_converted_to_ticks(tmp_path, project):
    path = tmp_path / "out.mid"
    export_midi(project, path)
    _, events = read_back(path)
    assert notes_of(events) == [(0, 480, 60), (480, 480, 62)]


def test_lyrics_placed_directly_before_their_notes(tmp_path, project):
    path = tmp_path / "out.mid"
    export_midi(project, path)
    _, events = read_back(path)
    assert [(t, m.text) for t, m in events if m.type == "lyrics"] == [
        (0, "さ"),
        (480, "くら"),
    ]
    for i, (_, msg) in enumerate(events):
        if msg.type == "lyrics":
            assert events[i + 1][1].type == "note_on"


def test_notes_without_lyrics_have_no_lyric_events(tmp_path):
    path = tmp_path / "out.mid"
    export_midi(Project(notes=[Note(0.0, 0.5, 60)]), path)
    _, events = read_back(path)
    assert not any(m.type == "lyrics" for _, m in events)


def test_repeated_pitch_note_off_comes_first(tmp_path):
    path = tmp_path / "out.mid"
    export_midi(Project(notes=[Note(0.0, 0.5, 60), Note(0.5, 1.0, 60)]), path)
    _, events = read_back(path)
    at_480 = [m.type for t, m in events if t == 480 and not m.is_meta]
    assert at_480 == ["note_off", "note_on"]
    assert notes_of(events) == [(0, 480, 60), (480, 480, 60)]


def test_empty_project_rejected(tmp_path):
    with pytest.raises(ExportError, match="no notes"):
        export_midi(Project(), tmp_path / "out.mid")


def test_unwritable_path(tmp_path, project):
    with pytest.raises(ExportError, match="Could not write"):
        export_midi(project, tmp_path / "missing-folder" / "out.mid")
