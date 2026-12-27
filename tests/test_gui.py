import json
import threading
from pathlib import Path

import numpy as np
import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QLineEdit, QMessageBox

from vocalis_analyzer.core.audio import load_audio
from vocalis_analyzer.core.demo import write_demo
from vocalis_analyzer.core.editing import NoteEditor
from vocalis_analyzer.core.model import (
    AnalysisSettings,
    F0Track,
    Note,
    Project,
    TimeSignature,
)
from vocalis_analyzer.core.project_io import load_project, save_project
from vocalis_analyzer.core.recovery import find_recovery, write_recovery
from vocalis_analyzer.gui.advanced_panel import AdvancedPanel
from vocalis_analyzer.gui.lyrics_dialog import LyricsDialog
from vocalis_analyzer.gui.main_window import MainWindow
from vocalis_analyzer.gui.music_settings import MusicSettingsBar
from vocalis_analyzer.gui.note_table import COL_LYRIC, COL_START, NoteTableModel
from vocalis_analyzer.gui.piano_roll import (
    ROW_HEIGHT,
    NoteItem,
    PianoRollView,
    pitch_to_y,
)
from vocalis_analyzer.gui.player import format_time
from vocalis_analyzer.gui.waveform_view import WaveformView
from vocalis_analyzer.gui.worker import AnalysisWorker


def test_lyrics_dialog_previews_syllables(qtbot):
    dialog = LyricsDialog(note_count=2)
    qtbot.addWidget(dialog)
    ok = dialog.buttons.button(dialog.buttons.StandardButton.Ok)
    assert not ok.isEnabled()
    dialog.text.setPlainText("きゃりー")
    assert dialog.syllables() == ["きゃ", "り", "ー"]
    assert "3 syllables for 2 notes" in dialog.preview.text()
    assert "will not fit" in dialog.preview.text()
    assert ok.isEnabled()


def test_window_applies_lyrics_from_selected_note(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    notes = [Note(i * 0.5, i * 0.5 + 0.5, 60) for i in range(4)]
    window._set_project(Project(notes=notes), None, dirty=False)
    window.table.selectRow(1)
    window.apply_lyrics(["さ", "く", "ら"])
    assert [n.lyric for n in window.project.notes] == ["", "さ", "く", "ら"]
    window.undo()
    assert [n.lyric for n in window.project.notes] == ["", "", "", ""]


def test_piano_roll_double_click_on_note_requests_lyric(roll, qtbot):
    with qtbot.waitSignal(roll.lyric_edit_requested) as blocker:
        qtbot.mouseDClick(
            roll.viewport(), Qt.MouseButton.LeftButton, pos=view_point(roll, 1.2, 64)
        )
    assert blocker.args == [1]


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
    assert model.data(model.index(0, 2)) == "C3 (60)"
    assert model.data(model.index(0, 2), Qt.ItemDataRole.EditRole) == "C3"
    assert model.data(model.index(0, 3)) == "ら"
    assert model.data(model.index(0, 0), background) is None
    assert model.data(model.index(1, 0), background) is not None


def test_table_edit_changes_note(qtbot):
    model = make_model([Note(0.0, 0.5, 60)])
    edited = []
    model.edited.connect(edited.append)
    assert model.setData(model.index(0, 2), "E3")
    assert model.data(model.index(0, 2)) == "E3 (64)"
    assert edited == [0]


def test_table_rejects_invalid_value(qtbot):
    model = make_model([Note(0.0, 0.5, 60)])
    errors = []
    model.edit_failed.connect(errors.append)
    assert not model.setData(model.index(0, 2), "H9")
    assert "not a note" in errors[0]
    assert not model.setData(model.index(0, 0), "soon")
    assert "not a time" in errors[1]


@pytest.mark.parametrize("text", ["nan", "inf"])
def test_table_rejects_times_that_are_not_ordinary_numbers(qtbot, text):
    model = make_model([Note(0.0, 0.5, 60)])
    errors = []
    model.edit_failed.connect(errors.append)
    assert not model.setData(model.index(0, 1), text)
    assert "ordinary numbers" in errors[0]
    assert model._notes[0].end == 0.5


@pytest.mark.parametrize("column", [0, 1, 2, 3], ids=["start", "end", "note", "lyric"])
def test_opening_a_cell_without_changing_it_is_not_an_edit(qtbot, column):
    # detected times have more decimals than the table shows
    note = Note(0.116099, 0.696599, 60, lyric="さ", confidence=0.4)
    model = make_model([note])
    edited = []
    model.edited.connect(edited.append)
    index = model.index(0, column)
    model.setData(index, model.data(index, Qt.ItemDataRole.EditRole))
    assert model._notes == [note]
    assert edited == []


def test_window_edit_undo_redo(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window._set_project(Project(notes=[Note(0.0, 0.5, 60)]), None, dirty=False)
    model = window.table_model
    assert model.setData(model.index(0, 2), "E3")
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


def test_music_bar_shows_project_without_emitting(qtbot):
    bar = MusicSettingsBar()
    qtbot.addWidget(bar)
    changes = []
    bar.changed.connect(lambda: changes.append(1))
    bar.set_values(
        Project(
            tempo_bpm=101.0, first_beat_offset=0.25, time_signature=TimeSignature(3, 4)
        )
    )
    assert bar.values() == (101.0, 0.25, TimeSignature(3, 4))
    assert changes == []


def test_music_bar_adds_uncommon_time_signature(qtbot):
    bar = MusicSettingsBar()
    qtbot.addWidget(bar)
    bar.set_values(Project(time_signature=TimeSignature(5, 4)))
    assert bar.values()[2] == TimeSignature(5, 4)


def test_window_applies_music_settings(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window._set_project(Project(notes=[Note(0.0, 0.5, 60)]), None, dirty=False)
    window.music_bar.tempo.setValue(101.0)
    window.music_bar.time_signature.setCurrentText("3/4")
    window.music_bar.set_first_beat(1.5)
    assert window.project.tempo_bpm == 101.0
    assert window.project.time_signature == TimeSignature(3, 4)
    assert window.project.first_beat_offset == 1.5
    assert window.dirty
    assert "101 BPM" in window.info.text()


def test_loading_project_is_not_an_edit(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window._set_project(Project(tempo_bpm=140.0), None, dirty=False)
    assert window.music_bar.values()[0] == 140.0
    assert not window.dirty


def test_advanced_panel_round_trip(qtbot):
    panel = AdvancedPanel()
    qtbot.addWidget(panel)
    panel.set_values(
        AnalysisSettings(
            fmin_hz=110.0,
            fmax_hz=880.0,
            voicing_threshold=0.3,
            min_note_length=0.05,
            smoothing=9,
        )
    )
    settings = panel.settings()
    assert settings.fmin_hz == pytest.approx(110.0)
    assert settings.fmax_hz == pytest.approx(880.0)
    assert settings.voicing_threshold == pytest.approx(0.3)
    assert settings.min_note_length == pytest.approx(0.05)
    assert settings.smoothing == 9


def test_advanced_panel_rejects_inverted_range(qtbot):
    panel = AdvancedPanel()
    qtbot.addWidget(panel)
    panel.lowest.setCurrentIndex(panel.lowest.count() - 1)
    panel.highest.setCurrentIndex(0)
    with pytest.raises(ValueError, match="lowest note"):
        panel.settings()


def test_advanced_panel_restore_defaults(qtbot):
    panel = AdvancedPanel()
    qtbot.addWidget(panel)
    panel.threshold.setValue(0.9)
    panel.defaults_button.click()
    assert panel.threshold.value() == pytest.approx(0.5)


def test_advanced_mode_hidden_by_default(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    assert window.advanced_panel.isHidden()
    window.advanced_action.setChecked(True)
    assert not window.advanced_panel.isHidden()


def test_applying_new_settings_marks_project_unsaved(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.apply_analysis_settings(AnalysisSettings())  # unchanged: not an edit
    assert not window.dirty
    window.apply_analysis_settings(AnalysisSettings(smoothing=9))
    assert window.project.settings.smoothing == 9
    assert window.dirty


def test_autosave_only_when_there_are_unsaved_changes(qtbot, tmp_path):
    window = MainWindow(recovery_dir=tmp_path)
    qtbot.addWidget(window)
    window.autosave()
    assert find_recovery(tmp_path) is None
    window._set_project(Project(notes=[Note(0.0, 0.5, 60)]), None, dirty=False)
    window.add_note()  # an edit makes the project unsaved
    window.autosave()
    assert len(find_recovery(tmp_path).project.notes) == 2


def test_saving_removes_recovery_file(qtbot, tmp_path):
    window = MainWindow(recovery_dir=tmp_path / "rec")
    qtbot.addWidget(window)
    window._set_project(Project(notes=[Note(0.0, 0.5, 60)]), None, dirty=True)
    window.autosave()
    assert find_recovery(tmp_path / "rec") is not None
    assert window._write(tmp_path / "song.vocalis")
    assert find_recovery(tmp_path / "rec") is None


def test_restore_recovered_work(qtbot, tmp_path):
    original = tmp_path / "song.vocalis"
    write_recovery(Project(notes=[Note(0.0, 0.5, 64)]), original, tmp_path)
    window = MainWindow(recovery_dir=tmp_path)
    qtbot.addWidget(window)
    window.restore_recovery(find_recovery(tmp_path))
    assert window.project.notes[0].pitch == 64
    assert window.project_path == original
    assert window.dirty
    assert window.windowTitle().startswith("song.vocalis*")


def test_no_recovery_question_when_nothing_to_recover(qtbot, tmp_path):
    window = MainWindow(recovery_dir=tmp_path)
    qtbot.addWidget(window)
    window.check_recovery()  # returns quietly; no dialog is shown
    assert not window.dirty


def test_worker_reports_out_of_memory(make_sine, write_audio, qtbot, monkeypatch):
    path = write_audio("vocal.wav", make_sine(220, 1.0))

    def no_memory(*args, **kwargs):
        raise MemoryError

    monkeypatch.setattr("vocalis_analyzer.gui.worker.run_analysis", no_memory)
    worker = AnalysisWorker(str(path), AnalysisSettings())
    errors = []
    worker.failed.connect(errors.append)
    worker.run()
    assert "not enough memory" in errors[0]


@pytest.fixture
def dialogs(monkeypatch):
    """Record message boxes instead of showing them; questions get 'Discard'."""
    shown = []

    def record(answer):
        def show(parent, title, text, *args):
            shown.append(text)
            return answer

        return show

    buttons = QMessageBox.StandardButton
    monkeypatch.setattr(QMessageBox, "question", record(buttons.Discard))
    monkeypatch.setattr(QMessageBox, "warning", record(buttons.Ok))
    monkeypatch.setattr(QMessageBox, "information", record(buttons.Ok))
    return shown


@pytest.fixture
def slow_analysis(monkeypatch):
    """Replace the analysis with one that waits until the test calls set()."""
    release = threading.Event()

    def wait_then_return_one_note(project, progress=None):
        release.wait(timeout=10)
        project.notes = [Note(0.0, 0.5, 72)]

    monkeypatch.setattr(
        "vocalis_analyzer.gui.worker.run_analysis", wait_then_return_one_note
    )
    return release


@pytest.mark.parametrize("how", ["escape", "close button"])
def test_progress_window_stays_until_the_analysis_ends(
    qtbot, dialogs, slow_analysis, how
):
    window = MainWindow()
    qtbot.addWidget(window)
    window._set_project(Project(audio_path="song.wav"), None, dirty=False)
    window.show()
    window._start_analysis()
    progress = window._progress
    try:
        if how == "escape":
            qtbot.keyClick(progress, Qt.Key.Key_Escape)
        else:
            progress.close()
        assert progress.isVisible()  # so the main window stays blocked
        window.close()  # closing now would destroy the running thread
        assert window.isVisible()
    finally:
        slow_analysis.set()
        qtbot.waitUntil(window._thread.isFinished)
    assert window._progress is None
    assert QApplication.activeModalWidget() is None
    assert [note.pitch for note in window.project.notes] == [72]


@pytest.fixture
def saved_window(qtbot, tmp_path, dialogs):
    """An active window showing a saved project with three notes."""
    path = tmp_path / "song.vocalis"
    notes = [
        Note(0.5, 1.0, 60, lyric="さ"),
        Note(1.5, 2.0, 62, lyric="く"),
        Note(2.5, 3.0, 64, lyric="ら"),
    ]
    save_project(Project(notes=notes), path)
    window = MainWindow()
    qtbot.addWidget(window)
    window._set_project(load_project(path), path, dirty=False)
    with qtbot.waitActive(window):
        window.show()
    return window


def type_in_cell(window, row, column, text):
    """Open a table cell and type into it, without pressing Enter."""
    index = window.table_model.index(row, column)
    window.table.setCurrentIndex(index)
    window.table.edit(index)
    window.table.viewport().findChild(QLineEdit).setText(text)


def type_tempo(window, qtbot, text):
    """Type into the tempo field, without pressing Enter."""
    tempo = window.music_bar.tempo
    tempo.setFocus()
    tempo.selectAll()
    qtbot.keyClicks(tempo, text)


def test_saving_includes_a_lyric_still_being_typed(saved_window):
    type_in_cell(saved_window, 1, COL_LYRIC, "み")
    assert saved_window.save()
    assert load_project(saved_window.project_path).notes[1].lyric == "み"
    assert not saved_window.dirty


def test_saving_includes_a_tempo_still_being_typed(saved_window, qtbot):
    type_tempo(saved_window, qtbot, "101")
    assert saved_window.save()
    assert load_project(saved_window.project_path).tempo_bpm == 101.0
    assert not saved_window.dirty


def test_saving_reports_an_invalid_value_still_being_typed(saved_window, dialogs):
    type_in_cell(saved_window, 1, COL_START, "soon")
    assert saved_window.save()
    assert "'soon' is not a time" in dialogs[0]
    assert load_project(saved_window.project_path).notes[1].start == 1.5


def test_exporting_includes_a_lyric_still_being_typed(
    saved_window, tmp_path, monkeypatch
):
    target = tmp_path / "out.vsqx"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(target), ""))
    type_in_cell(saved_window, 1, COL_LYRIC, "み")
    saved_window.export()
    assert ">み<" in target.read_text(encoding="utf-8")


def test_closing_asks_about_a_value_still_being_typed(saved_window, qtbot, dialogs):
    type_tempo(saved_window, qtbot, "101")
    saved_window.close()
    assert dialogs == ["Do you want to save your changes first?"]


def test_lyrics_go_to_the_selected_note_after_saving(saved_window):
    saved_window.table.selectRow(1)
    assert saved_window.save()
    assert saved_window._selected_rows() == [1]
    saved_window.apply_lyrics(["み"])
    assert [n.lyric for n in saved_window.project.notes] == ["さ", "み", "ら"]


def test_changing_the_tempo_keeps_the_selection(saved_window):
    saved_window.table.selectRow(1)
    saved_window.music_bar.tempo.setValue(101.0)
    assert saved_window._selected_rows() == [1]
    assert saved_window.piano_roll._selected_row == 1
    assert saved_window.waveform._highlight == (1.5, 2.0)


def test_deleting_a_note_clears_the_selection(saved_window):
    # the rows move up, so row 1 is now a different note
    saved_window.table.selectRow(1)
    saved_window.delete_notes()
    assert saved_window._selected_rows() == []
    assert saved_window.piano_roll._selected_row is None
    assert saved_window.waveform._highlight is None


def test_clicking_empty_space_deselects_the_note(saved_window, qtbot):
    roll, left = saved_window.piano_roll, Qt.MouseButton.LeftButton
    qtbot.mouseClick(roll.viewport(), left, pos=view_point(roll, 1.7, 62))
    assert saved_window._selected_rows() == [1]
    qtbot.mouseClick(roll.viewport(), left, pos=view_point(roll, 4.5, 64))
    assert saved_window._selected_rows() == []
    assert saved_window.waveform._highlight is None
    saved_window.delete_notes()  # nothing is selected, so nothing is deleted
    assert len(saved_window.project.notes) == 3


def test_opening_a_damaged_project_keeps_the_current_one(
    saved_window, tmp_path, monkeypatch, dialogs
):
    data = json.loads(saved_window.project_path.read_text(encoding="utf-8"))
    data["notes"][0]["pitch"] = 60.0  # valid JSON, but not a valid MIDI number
    damaged = tmp_path / "damaged.vocalis"
    damaged.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(damaged), ""))
    saved_window.open_project()
    assert "damaged or incomplete" in dialogs[0]
    assert saved_window.project_path.name == "song.vocalis"
    assert len(saved_window.project.notes) == 3


def test_first_hint_points_beginners_to_the_guide(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    assert "F1" in window.hint.text()
    assert "Demo" in window.hint.text()


def test_import_audio_file(qtbot, tmp_path):
    window = MainWindow(recovery_dir=tmp_path / "data" / "recovery")
    qtbot.addWidget(window)
    assert window.import_audio_file(write_demo(tmp_path / "vocal.wav"))
    assert window.analyze_action.isEnabled()
    assert "Step 2" in window.hint.text()


def test_open_demo_recording(qtbot, tmp_path):
    window = MainWindow(recovery_dir=tmp_path / "data" / "recovery")
    qtbot.addWidget(window)
    window.open_demo_recording()
    assert Path(window.project.audio_path).name == "demo-vocal.wav"
    assert window.analyze_action.isEnabled()
    assert "Demo recording loaded" in window.statusBar().currentMessage()
