import pytest

from vocalis_analyzer.core.editing import NoteEditor
from vocalis_analyzer.core.model import Note, Project
from vocalis_analyzer.core.pipeline import export_project


@pytest.fixture(params=["out.vsqx", "out.mid"])
def target(request, tmp_path):
    """Runs each test once per export format."""
    return tmp_path / request.param


def test_notes_left_out_of_the_export_are_reported(target):
    project = Project(
        notes=[Note(0.0, 0.5, 60, lyric="さ"), Note(0.5, 1.0, 60, lyric="く")]
    )
    NoteEditor(project).add_note_after(0)  # starts together with the second note
    [warning] = export_project(project, target)
    assert "1 note(s) were not exported" in warning


def test_trimmed_notes_are_not_reported(target):
    # the notes overlap, but they start at different times: both are exported
    project = Project(
        notes=[Note(0.0, 1.0, 60, lyric="さ"), Note(0.5, 1.0, 64, lyric="く")]
    )
    assert export_project(project, target) == []
