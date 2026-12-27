import numpy as np
import pytest
from PySide6.QtCore import QPoint, QPointF, Qt

from vocalis_analyzer.core.audio import load_audio
from vocalis_analyzer.core.editing import NoteEditor
from vocalis_analyzer.core.model import AnalysisSettings, F0Track, Note, Project
from vocalis_analyzer.gui.main_window import MainWindow
from vocalis_analyzer.gui.note_table import NoteTableModel
from vocalis_analyzer.gui.piano_roll import (
    ROW_HEIGHT,
    NoteItem,
    PianoRollView,
    pitch_to_y,
)
from vocalis_analyzer.gui.player import format_time
from vocalis_analyzer.gui.waveform_view import WaveformView
from vocalis_analyzer.gui.worker import AnalysisWorker


def make_model(notes):
    model = NoteTableModel()
    model.set_editor(NoteEditor(Project(notes=notes)))
    return model


def test_note_table_shows_notes_and_marks_uncertain_ones(qtbot):
    model = make_model(
        [
            Note(0.0, 0.5, 60, lyric="ら", confidence=0.9),
            Note(0.5, 1.0, 69, confidence=0.3),
        ]
    )
    background = Qt.ItemDataRole.BackgroundRole
    assert model.rowCount() == 2
    assert model.data(model.index(0, 2)) == "C4 (60)"
    assert model.data(model.index(0, 2), Qt.ItemDataRole.EditRole) == "C4"
    assert model.data(model.index(0, 3)) == "ら"
    assert model.data(model.index(0, 0), background) is None
    assert model.data(model.index(1, 0), background) is not None


def test_table_edit_changes_note(qtbot):
    model = make_model([Note(0.0, 0.5, 60)])
    edited = []
    model.edited.connect(edited.append)
    assert model.setData(model.index(0, 2), "E4")
    assert model.data(model.index(0, 2)) == "E4 (64)"
    assert edited == [0]


def test_table_rejects_invalid_value(qtbot):
    model = make_model([Note(0.0, 0.5, 60)])
    errors = []
    model.edit_failed.connect(errors.append)
    assert not model.setData(model.index(0, 2), "H9")
    assert "not a note" in errors[0]
    assert not model.setData(model.index(0, 0), "soon")
    assert "not a time" in errors[1]


def test_window_edit_undo_redo(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window._set_project(Project(notes=[Note(0.0, 0.5, 60)]), None, dirty=False)
    model = window.table_model
    assert model.setData(model.index(0, 2), "E4")
    qtbot.waitUntil(lambda: window.dirty)  # queued signal reaches the window
    assert window.undo_action.isEnabled()
    window.undo()
    assert window.project.notes[0].pitch == 60
    window.redo()
    assert window.project.notes[0].pitch == 64


def test_window_add_and_delete(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window._set_project(Project(notes=[Note(0.0, 0.5, 60)]), None, dirty=False)
    window.add_note()
    assert len(window.project.notes) == 2
    window.table.selectRow(0)
    window.delete_notes()
    assert len(window.project.notes) == 1
    window.undo()
    assert len(window.project.notes) == 2


def test_window_starts_at_import_step(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    assert "Import" in window.hint.text()
    assert not window.analyze_action.isEnabled()
    assert not window.export_action.isEnabled()


def test_window_updates_after_analysis(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window._on_analysis_finished(Project(notes=[Note(0.0, 0.5, 60)]))
    assert window.table_model.rowCount() == 1
    assert window.export_action.isEnabled()
    assert window.dirty
    assert window.windowTitle().startswith("Untitled*")


def test_worker_reports_result_and_progress(make_sine, write_audio, qtbot):
    path = write_audio("vocal.wav", make_sine(220, 1.0))
    worker = AnalysisWorker(str(path), AnalysisSettings())
    results, progress = [], []
    worker.finished.connect(results.append)
    worker.progress.connect(progress.append)
    worker.run()  # call directly: runs in the test thread
    assert [n.pitch for n in results[0].notes] == [57]
    assert progress[-1] == pytest.approx(1.0)


def test_worker_reports_errors(write_audio, qtbot):
    path = write_audio("silent.wav", np.zeros(22050, np.float32))
    worker = AnalysisWorker(str(path), AnalysisSettings())
    errors = []
    worker.failed.connect(errors.append)
    worker.run()
    assert "silent" in errors[0]


@pytest.mark.parametrize(
    "seconds, text",
    [
        (0, "0:00.0"),
        (5.25, "0:05.2"),
        (65.3, "1:05.3"),
        (59.96, "1:00.0"),
        (-1, "0:00.0"),
    ],
)
def test_format_time(seconds, text):
    assert format_time(seconds) == text


def test_waveform_paints_with_and_without_audio(make_sine, write_audio, qtbot):
    view = WaveformView()
    qtbot.addWidget(view)
    view.resize(300, 100)
    view.grab()  # paints with no audio: shows the hint text
    view.set_audio(load_audio(write_audio("v.wav", make_sine(220, 1.0))))
    view.set_highlight((0.2, 0.4))
    view.set_position(0.5)
    assert not view.grab().isNull()


def test_waveform_click_requests_seek(make_sine, write_audio, qtbot):
    view = WaveformView()
    qtbot.addWidget(view)
    view.resize(200, 100)
    view.show()
    view.set_audio(load_audio(write_audio("v.wav", make_sine(220, 2.0))))
    with qtbot.waitSignal(view.seek_requested) as blocker:
        qtbot.mouseClick(view, Qt.MouseButton.LeftButton, pos=QPoint(100, 50))
    assert blocker.args[0] == pytest.approx(1.0, abs=0.02)


def test_window_loads_audio_for_playback(make_sine, write_audio, qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    path = write_audio("v.wav", make_sine(220, 2.0))
    project = Project(audio_path=str(path), notes=[Note(0.5, 1.0, 57)])
    window._set_project(project, None, dirty=False)
    assert window.play_action.isEnabled()
    assert window.play_note_action.isEnabled()
    assert window.time_label.text() == "0:00.0 / 0:02.0"
    window.table.selectRow(0)
    assert window.waveform._highlight == (0.5, 1.0)


@pytest.fixture
def roll(qtbot):
    view = PianoRollView()
    qtbot.addWidget(view)
    view.resize(800, 400)
    view.show()
    project = Project(
        notes=[Note(0.0, 0.5, 60, confidence=0.3), Note(1.0, 1.5, 64)],
        f0=F0Track([0.0, 0.01, 0.02], [261.6, None, 262.0], [0.9, 0.1, 0.9]),
    )
    view.set_project(project, duration=2.0)
    return view


def view_point(view, seconds, pitch):
    """Viewport position of the middle of a pitch row at a time."""
    scene = QPointF(seconds * view.px_per_second, pitch_to_y(pitch) + ROW_HEIGHT / 2)
    return view.mapFromScene(scene)


def test_piano_roll_draws_notes_and_curve(roll):
    notes = [i for i in roll.scene().items() if isinstance(i, NoteItem)]
    assert len(notes) == 2
    assert any(item.low for item in notes)  # the uncertain note is marked
    assert not roll.grab().isNull()  # background, grid and curve paint without errors


def test_piano_roll_drag_moves_note(roll, qtbot):
    start = view_point(roll, 0.25, 60)
    target = view_point(roll, 1.25 + 1.0, 61)  # 1 s later (beyond note 2), 1 row up
    with qtbot.waitSignal(roll.note_edited) as blocker:
        qtbot.mousePress(roll.viewport(), Qt.MouseButton.LeftButton, pos=start)
        qtbot.mouseMove(roll.viewport(), pos=target)
        qtbot.mouseRelease(roll.viewport(), Qt.MouseButton.LeftButton, pos=target)
    row, new_start, new_end, pitch, what = blocker.args
    assert (row, pitch, what) == (0, 61, "Move note")
    assert new_start == pytest.approx(2.0, abs=0.02)
    assert new_end - new_start == pytest.approx(0.5)


def test_piano_roll_click_selects_without_editing(roll, qtbot):
    clicked, edited = [], []
    roll.note_clicked.connect(clicked.append)
    roll.note_edited.connect(lambda *args: edited.append(args))
    qtbot.mouseClick(
        roll.viewport(), Qt.MouseButton.LeftButton, pos=view_point(roll, 1.2, 64)
    )
    assert clicked == [1]
    assert edited == []


def test_piano_roll_double_click_requests_new_note(roll, qtbot):
    with qtbot.waitSignal(roll.add_requested) as blocker:
        qtbot.mouseDClick(
            roll.viewport(), Qt.MouseButton.LeftButton, pos=view_point(roll, 0.75, 67)
        )
    start, pitch = blocker.args
    assert pitch == 67
    assert start == pytest.approx(0.75, abs=0.02)


def test_window_applies_roll_edit_with_undo(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window._set_project(Project(notes=[Note(0.0, 0.5, 60)]), None, dirty=False)
    window._on_roll_edit(0, 1.0, 1.5, 62, "Move note")
    note = window.project.notes[0]
    assert (note.start, note.end, note.pitch) == (1.0, 1.5, 62)
    assert window.editor.undo_text() == "Move note"
    window.undo()
    assert window.project.notes[0].pitch == 60
