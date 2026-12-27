import numpy as np
import pytest
from PySide6.QtCore import Qt

from vocalis_analyzer.core.model import AnalysisSettings, Note, Project
from vocalis_analyzer.gui.main_window import MainWindow
from vocalis_analyzer.gui.note_table import NoteTableModel
from vocalis_analyzer.gui.worker import AnalysisWorker


def test_note_table_shows_notes_and_marks_uncertain_ones(qtbot):
    model = NoteTableModel()
    model.set_notes(
        [
            Note(0.0, 0.5, 60, lyric="ら", confidence=0.9),
            Note(0.5, 1.0, 69, confidence=0.3),
        ]
    )
    background = Qt.ItemDataRole.BackgroundRole
    assert model.rowCount() == 2
    assert model.data(model.index(0, 2)) == "C4 (60)"
    assert model.data(model.index(0, 3)) == "ら"
    assert model.data(model.index(0, 0), background) is None
    assert model.data(model.index(1, 0), background) is not None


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
