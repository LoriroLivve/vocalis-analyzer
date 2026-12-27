import pytest

from vocalis_analyzer.core.editing import NoteEditor, snap_to_grid
from vocalis_analyzer.core.model import Note, Project


@pytest.fixture
def editor():
    return NoteEditor(
        Project(
            notes=[
                Note(0.0, 0.5, 60, lyric="ら", confidence=0.4),
                Note(0.5, 1.0, 62),
                Note(1.0, 1.5, 64),
            ]
        )
    )


def pitches(editor):
    return [n.pitch for n in editor.notes]


def snapshot(editor):
    return [(n.start, n.end, n.pitch, n.lyric, n.confidence) for n in editor.notes]


def test_change_pitch_then_undo_and_redo(editor):
    editor.update_note(0, "Change pitch", pitch=61)
    assert pitches(editor) == [61, 62, 64]
    assert editor.undo_text() == "Change pitch"
    assert editor.undo()
    assert pitches(editor) == [60, 62, 64]
    assert editor.redo_text() == "Change pitch"
    assert editor.redo()
    assert pitches(editor) == [61, 62, 64]


def test_invalid_edit_changes_nothing(editor):
    before = snapshot(editor)
    with pytest.raises(ValueError):
        editor.update_note(0, "Change pitch", pitch=200)
    with pytest.raises(ValueError):
        editor.update_note(0, "Change end", end=-1.0)
    assert snapshot(editor) == before
    assert not editor.can_undo()


def test_unchanged_value_is_not_an_edit(editor):
    editor.update_note(1, "Change pitch", pitch=62)
    assert not editor.can_undo()


def test_editing_pitch_marks_note_as_checked(editor):
    editor.update_note(0, "Change pitch", pitch=61)
    assert editor.notes[0].confidence == 1.0


def test_editing_lyric_keeps_confidence(editor):
    editor.update_note(0, "Edit lyric", lyric="り")
    assert editor.notes[0].lyric == "り"
    assert editor.notes[0].confidence == 0.4


def test_move_keeps_duration_and_resorts(editor):
    row = editor.move_note(0, 2.0)
    assert row == 2
    moved = editor.notes[2]
    assert (moved.start, moved.end, moved.pitch) == (2.0, 2.5, 60)


def test_add_note_after_selected_row(editor):
    row = editor.add_note_after(2)
    assert row == 3
    assert (editor.notes[3].start, editor.notes[3].pitch) == (1.5, 64)


def test_add_note_to_empty_project():
    editor = NoteEditor(Project())
    assert editor.add_note_after(None) == 0
    note = editor.notes[0]
    assert (note.start, note.end, note.pitch) == (0.0, 0.5, 60)


def test_delete_and_undo(editor):
    editor.delete_notes([0, 2])
    assert pitches(editor) == [62]
    assert editor.undo_text() == "Delete 2 notes"
    editor.undo()
    assert pitches(editor) == [60, 62, 64]


def test_delete_nothing_is_not_an_edit(editor):
    editor.delete_notes([])
    assert not editor.can_undo()


def test_new_edit_clears_redo(editor):
    editor.update_note(0, "Change pitch", pitch=61)
    editor.undo()
    editor.update_note(1, "Change pitch", pitch=63)
    assert not editor.can_redo()


def test_undo_restores_exact_previous_state(editor):
    original = snapshot(editor)
    editor.move_note(0, 3.0)
    editor.update_note(0, "Edit lyric", lyric="x")
    editor.delete_notes([1])
    while editor.undo():
        pass
    assert snapshot(editor) == original


def test_history_is_limited():
    editor = NoteEditor(Project(notes=[Note(0.0, 0.5, 60)]), max_history=3)
    for pitch in range(61, 66):
        editor.update_note(0, "Change pitch", pitch=pitch)
    undone = 0
    while editor.undo():
        undone += 1
    assert undone == 3
    assert editor.notes[0].pitch == 62


def test_undo_and_redo_with_empty_history(editor):
    assert not editor.undo()
    assert not editor.redo()
    assert editor.undo_text() == ""


@pytest.mark.parametrize(
    "seconds, expected",
    [(0.0, 0.0), (0.06, 0.0), (0.07, 0.125), (0.5, 0.5), (1.01, 1.0)],
)
def test_snap_to_grid_at_120_bpm(seconds, expected):
    # 120 BPM: a quarter note is 0.5 s, so a 16th note is 0.125 s
    assert snap_to_grid(Project(tempo_bpm=120.0), seconds) == pytest.approx(expected)


def test_snap_to_grid_respects_first_beat_offset():
    project = Project(tempo_bpm=120.0, first_beat_offset=0.1)
    assert snap_to_grid(project, 0.12) == pytest.approx(0.1)
    assert snap_to_grid(project, 0.2) == pytest.approx(0.225)


def test_add_note_returns_sorted_row(editor):
    row = editor.add_note(Note(0.75, 0.9, 70))
    assert row == 2
    assert editor.undo_text() == "Add note"
