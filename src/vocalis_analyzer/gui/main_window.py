"""Main window: Import -> Analyze -> Review -> (Correct) -> Export."""

from pathlib import Path

from PySide6.QtCore import Qt, QThread, QTimer, Slot
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QSplitter,
    QTableView,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from vocalis_analyzer.core.audio import AudioError, is_silent, load_audio
from vocalis_analyzer.core.demo import write_demo
from vocalis_analyzer.core.editing import NoteEditor
from vocalis_analyzer.core.export_common import ExportError
from vocalis_analyzer.core.lyrics import lyric_targets
from vocalis_analyzer.core.model import AnalysisSettings, Note, Project
from vocalis_analyzer.core.notes import is_low_confidence, midi_to_name
from vocalis_analyzer.core.pipeline import export_project
from vocalis_analyzer.core.project_io import (
    PROJECT_EXTENSION,
    ProjectError,
    load_project,
    missing_audio,
    save_project,
)
from vocalis_analyzer.core.recovery import (
    RecoveryInfo,
    clear_recovery,
    default_recovery_dir,
    find_recovery,
    write_recovery,
)
from vocalis_analyzer.gui.advanced_panel import AdvancedPanel
from vocalis_analyzer.gui.lyrics_dialog import LyricsDialog
from vocalis_analyzer.gui.music_settings import MusicSettingsBar
from vocalis_analyzer.gui.note_table import NoteTableModel
from vocalis_analyzer.gui.piano_roll import PianoRollView
from vocalis_analyzer.gui.player import AudioPlayer, format_time
from vocalis_analyzer.gui.waveform_view import WaveformView
from vocalis_analyzer.gui.worker import AnalysisWorker

APP_NAME = "Vocalis Analyzer"
AUTOSAVE_INTERVAL_MS = 60_000  # one minute
AUDIO_FILTER = "Audio files (*.wav *.flac *.mp3);;All files (*)"
PROJECT_FILTER = f"Vocalis project (*{PROJECT_EXTENSION})"
EXPORT_FILTER = "VOCALOID4 file (*.vsqx);;MIDI file (*.mid)"
Yes = QMessageBox.StandardButton.Yes
GETTING_STARTED = """<h3>Welcome to Vocalis Analyzer</h3>
<p>This app turns a recorded singing voice into notes and lyrics for VOCALOID.</p>
<ol>
<li><b>Import Audio</b>: choose an <i>isolated vocal</i>, a recording of only the
voice without instruments (for example an official a cappella track).</li>
<li><b>Analyze</b>: the app finds the sung notes.</li>
<li><b>Check</b>: set the song's tempo, then compare the notes with the black pitch
line. Orange notes are uncertain: click one and press <b>P</b> to hear it, then drag
it to the right pitch.</li>
<li><b>Lyrics</b>: click the first note and choose <b>Enter Lyrics</b> to type the
words in kana, for example さくら.</li>
<li><b>Export</b>: save a <i>.vsqx</i> file and open it in VOCALOID4.</li>
</ol>
<p><b>No recording at hand?</b> Choose <b>Help &rarr; Open Demo Recording</b> to
practise every step with three test tones.</p>
<p>Open this guide again at any time with <b>F1</b>.</p>"""


class AnalysisProgressDialog(QProgressDialog):
    """Stays open until the analysis ends, because it cannot be cancelled.

    Closing it early would unblock the main window while the analysis thread is
    still running, and its result could then replace another project's notes.
    """

    def reject(self) -> None:  # called when the user presses Esc
        pass

    def closeEvent(self, event) -> None:  # the X button in the title bar
        event.ignore()


class MainWindow(QMainWindow):
    def __init__(self, recovery_dir: Path | None = None):
        super().__init__()
        self.recovery_dir = recovery_dir or default_recovery_dir()
        self.data_dir = self.recovery_dir.parent  # the app's folder for user data
        self.project = Project()
        self.project_path: Path | None = None
        self.dirty = False
        self._thread: QThread | None = None
        self._worker: AnalysisWorker | None = None
        self._progress: QProgressDialog | None = None
        self._audio = None  # loaded Audio, used for the waveform
        self._shown_notes: list[Note] | None = None  # the list the table shows now
        self.player = AudioPlayer(self)
        self.waveform = WaveformView()
        self.music_bar = MusicSettingsBar()
        self.advanced_panel = AdvancedPanel()
        self.advanced_panel.hide()  # Basic Mode is the default
        self.piano_roll = PianoRollView()
        self.time_label = QLabel()

        self.hint = QLabel()
        self.hint.setWordWrap(True)
        self.hint.setStyleSheet("font-size: 15px; font-weight: bold; padding: 6px;")
        self.info = QLabel()
        self.table_model = NoteTableModel(self)
        self.editor = NoteEditor(self.project)
        self.table_model.set_editor(self.editor)
        queued = Qt.ConnectionType.QueuedConnection
        self.table_model.edited.connect(self._after_edit, type=queued)
        self.table_model.edit_failed.connect(self._on_edit_failed, type=queued)
        self.table = QTableView()
        self.table.setModel(self.table_model)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self._create_actions()

        transport = QHBoxLayout()
        for action in (self.play_action, self.stop_action, self.play_note_action):
            button = QToolButton()
            button.setDefaultAction(action)  # button follows the action's state
            transport.addWidget(button)
        transport.addStretch()
        transport.addWidget(self.time_label)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addWidget(self.hint)
        layout.addWidget(self.info)
        layout.addWidget(self.music_bar)
        layout.addWidget(self.advanced_panel)
        layout.addWidget(self.waveform)
        layout.addLayout(transport)
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(self.piano_roll)
        splitter.addWidget(self.table)
        splitter.setSizes([450, 200])
        layout.addWidget(splitter, stretch=1)
        self.setCentralWidget(central)

        self.player.position_changed.connect(self._on_position)
        self.player.playing_changed.connect(self._on_playing_changed)
        self.player.error.connect(self._on_player_error)
        self.waveform.seek_requested.connect(self.player.seek)
        self.table.selectionModel().selectionChanged.connect(self._on_selection_changed)
        self.piano_roll.note_clicked.connect(self.table.selectRow)
        self.piano_roll.seek_requested.connect(self.player.seek)
        # A click on empty space also deselects the note in the table, so Delete
        # cannot remove a note that no longer looks selected.
        self.piano_roll.seek_requested.connect(self.table.clearSelection)
        self.piano_roll.note_edited.connect(self._on_roll_edit, type=queued)
        self.piano_roll.add_requested.connect(self._on_roll_add, type=queued)
        self.piano_roll.lyric_edit_requested.connect(self._edit_note_lyric, type=queued)
        self.music_bar.changed.connect(self._on_music_settings_changed)
        self.music_bar.use_playhead_requested.connect(self._on_use_playhead)
        self.advanced_panel.reanalyze_requested.connect(self.reanalyze)

        self.resize(1000, 750)
        self._on_position(0.0)
        self._refresh()

        self._autosave_timer = QTimer(self)
        self._autosave_timer.setInterval(AUTOSAVE_INTERVAL_MS)
        self._autosave_timer.timeout.connect(self.autosave)
        self._autosave_timer.start()

    # ----- setup -------------------------------------------------------------

    def _action(self, text, slot, shortcut=None, tip=""):
        action = QAction(text, self)
        action.triggered.connect(slot)
        if shortcut is not None:
            action.setShortcut(shortcut)
        action.setToolTip(tip)
        action.setStatusTip(tip)
        return action

    def _create_actions(self) -> None:
        keys = QKeySequence.StandardKey
        self.new_action = self._action(
            "&New Project", self.new_project, keys.New, "Start a new, empty project"
        )
        self.open_action = self._action(
            "&Open Project...", self.open_project, keys.Open, "Open a saved project"
        )
        self.save_action = self._action(
            "&Save", self.save, keys.Save, "Save notes, lyrics and settings"
        )
        self.save_as_action = self._action(
            "Save &As...", self.save_as, keys.SaveAs, "Save under a new name"
        )
        self.import_action = self._action(
            "Import Audio...",
            self.import_audio,
            QKeySequence("Ctrl+I"),
            "Choose an isolated vocal recording (WAV, FLAC or MP3)",
        )
        self.analyze_action = self._action(
            "Analyze",
            self.analyze,
            QKeySequence("F5"),
            "Detect the sung notes automatically",
        )
        self.export_action = self._action(
            "Export...",
            self.export,
            QKeySequence("Ctrl+E"),
            "Export for VOCALOID4 (.vsqx) or as a MIDI file",
        )
        self.quit_action = self._action("&Quit", self.close, keys.Quit)
        self.undo_action = self._action("Undo", self.undo, keys.Undo, "Undo")
        self.redo_action = self._action("Redo", self.redo, keys.Redo, "Redo")
        self.add_note_action = self._action(
            "Add Note",
            self.add_note,
            QKeySequence("Ins"),
            "Add a note after the selected note",
        )
        self.delete_action = self._action(
            "Delete Notes",
            self.delete_notes,
            keys.Delete,
            "Delete the selected notes (you can undo this)",
        )
        self.lyrics_action = self._action(
            "Enter Lyrics...",
            self.enter_lyrics,
            QKeySequence("Ctrl+L"),
            "Type a lyric line; its syllables go to the notes in order",
        )
        self.clear_lyrics_action = self._action(
            "Clear Lyrics",
            self.clear_lyrics,
            None,
            "Remove the lyrics of the selected notes",
        )
        self.play_action = self._action(
            "Play", self.toggle_playback, QKeySequence("Space"), "Play or pause"
        )
        self.stop_action = self._action(
            "Stop", self.player.stop, None, "Stop and go back to the start"
        )
        self.play_note_action = self._action(
            "Play Note",
            self.play_selected_note,
            QKeySequence("P"),
            "Play only the selected note, to check it by ear",
        )
        self.snap_action = QAction("Snap to Grid", self)
        self.snap_action.setCheckable(True)
        self.snap_action.setToolTip(
            "Align moved and resized notes to 16th notes (set the tempo first)"
        )
        self.snap_action.toggled.connect(self._on_snap_toggled)
        self.advanced_action = QAction("Advanced Mode", self)
        self.advanced_action.setCheckable(True)
        self.advanced_action.setToolTip("Show pitch-analysis settings")
        self.advanced_action.toggled.connect(self.advanced_panel.setVisible)
        self.getting_started_action = self._action(
            "Getting Started",
            self.show_getting_started,
            QKeySequence("F1"),
            "A short guide to the main steps",
        )
        self.demo_action = self._action(
            "Open Demo Recording",
            self.open_demo_recording,
            None,
            "Load a short test recording to try the app",
        )

        file_menu = self.menuBar().addMenu("&File")
        for action in (
            self.new_action,
            self.open_action,
            self.save_action,
            self.save_as_action,
        ):
            file_menu.addAction(action)
        file_menu.addSeparator()
        file_menu.addAction(self.import_action)
        file_menu.addAction(self.export_action)
        file_menu.addSeparator()
        file_menu.addAction(self.quit_action)

        edit_menu = self.menuBar().addMenu("&Edit")
        edit_menu.addAction(self.undo_action)
        edit_menu.addAction(self.redo_action)
        edit_menu.addSeparator()
        edit_menu.addAction(self.add_note_action)
        edit_menu.addAction(self.delete_action)
        edit_menu.addAction(self.lyrics_action)
        edit_menu.addAction(self.clear_lyrics_action)
        edit_menu.addAction(self.snap_action)

        playback_menu = self.menuBar().addMenu("&Playback")
        playback_menu.addAction(self.play_action)
        playback_menu.addAction(self.stop_action)
        playback_menu.addAction(self.play_note_action)

        view_menu = self.menuBar().addMenu("&View")
        view_menu.addAction(self.advanced_action)

        help_menu = self.menuBar().addMenu("&Help")
        help_menu.addAction(self.getting_started_action)
        help_menu.addAction(self.demo_action)

        toolbar = self.addToolBar("Workflow")
        toolbar.setMovable(False)
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        toolbar.addAction(self.import_action)
        toolbar.addAction(self.analyze_action)
        toolbar.addAction(self.export_action)
        toolbar.addSeparator()
        toolbar.addAction(self.save_action)
        toolbar.addSeparator()
        for action in (
            self.undo_action,
            self.redo_action,
            self.add_note_action,
            self.delete_action,
            self.lyrics_action,
            self.snap_action,
        ):
            toolbar.addAction(action)

    # ----- state -------------------------------------------------------------

    def _set_project(
        self, project: Project, path: Path | None, dirty: bool, audio=None
    ):
        self.project = project
        self.project_path = path
        self.dirty = dirty
        self._reset_editor()
        self.music_bar.set_values(project)
        self.advanced_panel.set_values(project.settings)
        if audio is not None:
            self._set_audio(audio)
        else:
            self._load_project_audio()
        self.piano_roll.set_project(self.project, self._duration())
        self._refresh()

    def _reset_editor(self) -> None:
        self.editor = NoteEditor(self.project)
        self.table_model.set_editor(self.editor)

    def _refresh(self) -> None:
        """Update title, hint, info line, table and enabled actions."""
        name = self.project_path.name if self.project_path else "Untitled"
        self.setWindowTitle(f"{name}{'*' if self.dirty else ''} - {APP_NAME}")

        notes = self.project.notes
        audio_ok = self.project.audio_path is not None and not missing_audio(
            self.project
        )
        self.analyze_action.setEnabled(audio_ok)
        self.advanced_panel.reanalyze_button.setEnabled(audio_ok)
        self.export_action.setEnabled(bool(notes))
        if notes is not self._shown_notes:
            # Every edit creates a new list. The same list means the notes did not
            # change (e.g. after saving), so the user's selection can stay.
            self._shown_notes = notes
            self.table_model.refresh()
            self.waveform.set_highlight(None)  # re-set when a row is selected
            self.piano_roll.select_row(None, scroll=False)
        self.undo_action.setEnabled(self.editor.can_undo())
        self.redo_action.setEnabled(self.editor.can_redo())
        self.undo_action.setToolTip(f"Undo: {self.editor.undo_text() or 'nothing'}")
        self.redo_action.setToolTip(f"Redo: {self.editor.redo_text() or 'nothing'}")
        self.delete_action.setEnabled(bool(notes))
        self.lyrics_action.setEnabled(bool(notes))
        self.clear_lyrics_action.setEnabled(bool(notes))
        has_audio = self._audio is not None
        self.play_action.setEnabled(has_audio)
        self.stop_action.setEnabled(has_audio)
        self.play_note_action.setEnabled(has_audio and bool(notes))
        self.piano_roll.rebuild()

        if not audio_ok and not notes:
            hint = (
                "Step 1: Import an isolated vocal recording (singing only). "
                "New here? Press F1 for a short guide, or try Help → Open Demo "
                "Recording."
            )
        elif not notes:
            hint = "Step 2: Click Analyze to detect the sung notes."
        else:
            hint = (
                "Step 3: Set the tempo and beat 1 so the bar lines match the song. "
                "Check the notes against the black pitch curve; orange notes are "
                "uncertain. Drag to move, drag the right edge to resize. "
                "Double-click a note for its lyric, or use Enter Lyrics for a whole "
                "line. Then Save or Export."
            )
        self.hint.setText(hint)

        if self.project.audio_path is None:
            audio = "none"
        else:
            audio = Path(self.project.audio_path).name
            if not audio_ok:
                audio += " (file not found)"
        low = sum(is_low_confidence(n) for n in notes)
        self.info.setText(
            f"Audio: {audio}   |   Notes: {len(notes)} ({low} uncertain)"
            f"   |   Tempo: {self.project.tempo_bpm:g} BPM"
        )

    def _show_error(self, title: str, message: str) -> None:
        QMessageBox.warning(self, title, message)

    def _confirm_discard(self) -> bool:
        """Ask to save unsaved changes. Return False if the user cancels."""
        self._commit_pending_edits()
        if not self.dirty:
            return True
        buttons = QMessageBox.StandardButton
        answer = QMessageBox.question(
            self,
            "Unsaved changes",
            "Do you want to save your changes first?",
            buttons.Save | buttons.Discard | buttons.Cancel,
            buttons.Save,
        )
        if answer == buttons.Save:
            return self.save()
        if answer == buttons.Discard:
            clear_recovery(self.recovery_dir)
            return True
        return False

    def _default_path(self, suffix: str) -> Path:
        if self.project_path is not None:
            return self.project_path.with_suffix(suffix)
        if self.project.audio_path is not None:
            return Path(self.project.audio_path).with_suffix(suffix)
        return Path.home() / f"untitled{suffix}"

    # ----- file actions ------------------------------------------------------

    def new_project(self) -> None:
        if self._confirm_discard():
            self._set_project(Project(), None, dirty=False)

    def import_audio(self) -> None:
        if not self._confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Import vocal recording", "", AUDIO_FILTER
        )
        if path:
            self.import_audio_file(path)

    def import_audio_file(self, path) -> bool:
        """Start a new project with this recording. Returns False if it fails."""
        try:
            audio = load_audio(path)
        except AudioError as exc:
            self._show_error("Could not import audio", str(exc))
            return False
        self._set_project(
            Project(audio_path=str(Path(path).resolve())), None, dirty=True, audio=audio
        )
        if is_silent(audio):
            self._show_error(
                "Silent recording",
                "This recording seems to be silent. Check that you chose the "
                "right file.",
            )
        else:
            self.statusBar().showMessage(
                f"Imported {Path(path).name} ({audio.duration:.1f} s).", 5000
            )
        return True

    def open_project(self) -> None:
        if not self._confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Open project", "", PROJECT_FILTER)
        if not path:
            return
        try:
            project = load_project(path)
        except ProjectError as exc:
            self._show_error("Could not open project", str(exc))
            return
        self._set_project(project, Path(path), dirty=False)
        if missing_audio(project):
            self._locate_missing_audio()

    def _locate_missing_audio(self) -> None:
        answer = QMessageBox.question(
            self,
            "Audio file not found",
            f"The recording used by this project was not found:\n"
            f"{self.project.audio_path}\n\n"
            "Your notes and lyrics are safe. Locate the audio file now?",
        )
        if answer != Yes:
            return
        path, _ = QFileDialog.getOpenFileName(self, "Locate audio", "", AUDIO_FILTER)
        if path:
            self.project.audio_path = str(Path(path).resolve())
            self._load_project_audio()
            self.dirty = True
            self._refresh()

    def _commit_pending_edits(self) -> None:
        """Apply text still being typed in a table cell or a number field.

        Qt applies such text only after Enter or when the field loses the focus,
        and a shortcut like Ctrl+S does neither.
        """
        self.table.setFocus()
        QApplication.sendPostedEvents(self)  # handle the queued `edited` signal now

    def save(self) -> bool:
        self._commit_pending_edits()
        if self.project_path is None:
            return self.save_as()
        return self._write(self.project_path)

    def save_as(self) -> bool:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save project",
            str(self._default_path(PROJECT_EXTENSION)),
            PROJECT_FILTER,
        )
        if not path:
            return False
        path = Path(path)
        if path.suffix.lower() != PROJECT_EXTENSION:
            path = path.with_name(path.name + PROJECT_EXTENSION)
        return self._write(path)

    def _write(self, path: Path) -> bool:
        try:
            save_project(self.project, path)
        except ProjectError as exc:
            self._show_error("Could not save", str(exc))
            return False
        self.project_path = path
        self.dirty = False
        clear_recovery(self.recovery_dir)
        self._refresh()
        self.statusBar().showMessage(f"Saved {path.name}", 5000)
        return True

    def export(self) -> None:
        self._commit_pending_edits()
        path, chosen_filter = QFileDialog.getSaveFileName(
            self, "Export", str(self._default_path(".vsqx")), EXPORT_FILTER
        )
        if not path:
            return
        path = Path(path)
        if not path.suffix:
            path = path.with_suffix(".mid" if "MIDI" in chosen_filter else ".vsqx")
        try:
            warnings = export_project(self.project, path)
        except ExportError as exc:
            self._show_error("Export failed", str(exc))
            return
        self.statusBar().showMessage(f"Exported {path.name}", 5000)
        if warnings:
            QMessageBox.information(
                self,
                "Export finished",
                f"Exported {path.name}.\n\n" + "\n\n".join(warnings),
            )

    # ----- editing -----------------------------------------------------------

    def _selected_rows(self) -> list[int]:
        selection = self.table.selectionModel().selectedRows()
        return sorted({index.row() for index in selection})

    def _after_edit(self, row: int | None = None) -> None:
        self.dirty = True
        self._refresh()
        if row is not None:
            self.table.selectRow(row)
            self.table.scrollTo(self.table_model.index(row, 0))

    def _on_edit_failed(self, message: str) -> None:
        self._show_error("Invalid value", message)

    def undo(self) -> None:
        if self.editor.undo():
            self._after_edit()

    def redo(self) -> None:
        if self.editor.redo():
            self._after_edit()

    def add_note(self) -> None:
        rows = self._selected_rows()
        self._after_edit(self.editor.add_note_after(rows[-1] if rows else None))

    def delete_notes(self) -> None:
        rows = self._selected_rows()
        if not rows:
            self.statusBar().showMessage("Select the notes to delete first.", 5000)
            return
        self.editor.delete_notes(rows)
        self._after_edit()
        self.statusBar().showMessage(
            f"Deleted {len(rows)} note(s). Use Undo to restore them.", 5000
        )

    def _duration(self) -> float:
        return self._audio.duration if self._audio is not None else 0.0

    def _on_snap_toggled(self, checked: bool) -> None:
        self.piano_roll.snap = checked

    def _on_roll_edit(self, row, start, end, pitch, description) -> None:
        try:
            new_row = self.editor.update_note(
                row, description, start=start, end=end, pitch=pitch
            )
        except ValueError as exc:
            self._show_error("Invalid edit", str(exc))
            self.piano_roll.rebuild()  # undo the on-screen preview
            return
        self._after_edit(new_row)

    def _on_roll_add(self, start: float, pitch: int) -> None:
        length = 60.0 / self.project.tempo_bpm  # one beat
        try:
            row = self.editor.add_note(Note(start, start + length, pitch))
        except ValueError as exc:
            self._show_error("Could not add note", str(exc))
            return
        self._after_edit(row)

    def _on_music_settings_changed(self) -> None:
        tempo, first_beat, time_signature = self.music_bar.values()
        project = self.project
        current = (project.tempo_bpm, project.first_beat_offset, project.time_signature)
        if (tempo, first_beat, time_signature) == current:
            return
        project.tempo_bpm = tempo
        project.first_beat_offset = first_beat
        project.time_signature = time_signature
        self.dirty = True
        self._refresh()  # redraws the grid in the piano roll

    def _on_use_playhead(self) -> None:
        self.music_bar.set_first_beat(self.player.position)

    def enter_lyrics(self) -> None:
        targets = lyric_targets(self._selected_rows(), len(self.project.notes))
        if not targets:
            self.statusBar().showMessage("Analyze or add notes first.", 5000)
            return
        dialog = LyricsDialog(len(targets), self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.apply_lyrics(dialog.syllables())

    def apply_lyrics(self, syllables: list[str]) -> None:
        """Give syllables to the target notes (see lyric_targets) as one undo step."""
        targets = lyric_targets(self._selected_rows(), len(self.project.notes))
        assigned, left_over = self.editor.set_lyrics(targets, syllables)
        if not assigned:
            return
        self._after_edit(targets[0])
        self.statusBar().showMessage(f"Lyrics added to {assigned} notes.", 5000)
        if left_over:
            self._show_error(
                "Not enough notes",
                f"{left_over} syllable(s) did not fit because there were not enough "
                "notes. Add notes, or select more notes, and enter the rest.",
            )

    def clear_lyrics(self) -> None:
        rows = self._selected_rows()
        if not rows:
            self.statusBar().showMessage("Select the notes to clear first.", 5000)
            return
        self.editor.set_lyrics(rows, [""] * len(rows))
        self._after_edit(rows[0])

    def _edit_note_lyric(self, row: int) -> None:
        note = self.project.notes[row]
        text, ok = QInputDialog.getText(
            self,
            "Lyric",
            f"Lyric for {midi_to_name(note.pitch)} at {note.start:.2f} s:",
            text=note.lyric,
        )
        if ok:
            self._after_edit(
                self.editor.update_note(row, "Edit lyric", lyric=text.strip())
            )

    # ----- analysis ----------------------------------------------------------

    def analyze(self) -> None:
        if self._confirm_replace_notes():
            self._start_analysis()

    def _confirm_replace_notes(self) -> bool:
        if not self.project.notes:
            return True
        answer = QMessageBox.question(
            self,
            "Analyze again?",
            "Analyzing again replaces all current notes and lyrics. Continue?",
        )
        return answer == Yes

    def reanalyze(self) -> None:
        """Advanced Mode: re-run the analysis with the panel's settings."""
        try:
            settings = self.advanced_panel.settings()
        except ValueError as exc:
            self._show_error("Invalid settings", str(exc))
            return
        if not self._confirm_replace_notes():
            return  # cancelled: settings and notes stay unchanged
        self.apply_analysis_settings(settings)
        self._start_analysis()

    def apply_analysis_settings(self, settings: AnalysisSettings) -> None:
        if settings != self.project.settings:
            self.project.settings = settings
            self.dirty = True

    def _start_analysis(self) -> None:
        self._progress = AnalysisProgressDialog(
            "Analyzing the singing...", "", 0, 100, self
        )
        self._progress.setWindowTitle(APP_NAME)
        self._progress.setWindowModality(Qt.WindowModality.WindowModal)
        self._progress.setCancelButton(None)
        self._progress.setAutoReset(False)  # stay open at 100% until notes are ready
        self._progress.setMinimumDuration(0)
        self._progress.setValue(0)
        self._progress.show()

        self._thread = QThread(self)
        self._worker = AnalysisWorker(self.project.audio_path, self.project.settings)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_analysis_finished)
        self._worker.failed.connect(self._on_analysis_failed)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._worker.deleteLater)
        self._thread.start()

    def _close_progress(self) -> None:
        if self._progress is not None:
            self._progress.hide()  # not close(), which this dialog ignores
            self._progress.deleteLater()
            self._progress = None

    @Slot(float)
    def _on_progress(self, fraction: float) -> None:
        if self._progress is not None:
            self._progress.setValue(int(fraction * 100))

    @Slot(object)
    def _on_analysis_finished(self, result: Project) -> None:
        self._close_progress()
        self.project.f0 = result.f0
        self.project.notes = result.notes
        self._reset_editor()
        self.dirty = True
        self._refresh()
        self.piano_roll.set_project(self.project, self._duration())
        if result.notes:
            self.statusBar().showMessage(f"Detected {len(result.notes)} notes.", 5000)
        else:
            QMessageBox.information(
                self,
                APP_NAME,
                "No singing was detected. Make sure the file is an isolated "
                "vocal recording without instruments.",
            )

    @Slot(str)
    def _on_analysis_failed(self, message: str) -> None:
        self._close_progress()
        self._show_error("Analysis failed", message)

    # ----- playback ----------------------------------------------------------

    def _set_audio(self, audio) -> None:
        self._audio = audio
        self.player.load(str(audio.path) if audio is not None else None)
        self.waveform.set_audio(audio)
        self.piano_roll.duration = self._duration()
        self._on_position(0.0)

    def _load_project_audio(self) -> None:
        """Load the project's audio for the waveform and playback, if it exists."""
        if self.project.audio_path is None or missing_audio(self.project):
            self._set_audio(None)
            return
        try:
            self._set_audio(load_audio(self.project.audio_path))
        except AudioError as exc:
            self._set_audio(None)
            self._show_error("Could not load audio", str(exc))
        self._refresh()

    def toggle_playback(self) -> None:
        if self._audio is not None:
            self.player.toggle()

    def play_selected_note(self) -> None:
        rows = self._selected_rows()
        if not rows or self._audio is None:
            self.statusBar().showMessage("Select a note to play it.", 5000)
            return
        note = self.project.notes[rows[0]]
        self.player.play_range(note.start, note.end)

    def _on_position(self, seconds: float) -> None:
        self.waveform.set_position(seconds)
        total = self._audio.duration if self._audio is not None else 0.0
        self.time_label.setText(f"{format_time(seconds)} / {format_time(total)}")
        self.piano_roll.set_position(seconds, follow=self.player.is_playing())

    def _on_playing_changed(self, playing: bool) -> None:
        self.play_action.setText("Pause" if playing else "Play")

    def _on_player_error(self, message: str) -> None:
        self._show_error("Playback problem", message)

    def _on_selection_changed(self, *_) -> None:
        rows = self._selected_rows()
        if not rows:
            self.waveform.set_highlight(None)
            self.piano_roll.select_row(None)
            return
        note = self.project.notes[rows[0]]
        self.waveform.set_highlight((note.start, note.end))
        self.piano_roll.select_row(rows[0])
        if not self.player.is_playing():
            self.player.seek(note.start)

    # ----- autosave and recovery ---------------------------------------------

    def autosave(self) -> None:
        """Write unsaved work to the recovery file (called every minute)."""
        if not self.dirty:
            return
        try:
            write_recovery(self.project, self.project_path, self.recovery_dir)
        except OSError:
            self.statusBar().showMessage(
                "Autosave failed: the recovery file could not be written.", 5000
            )

    def check_recovery(self) -> None:
        """At startup: offer to restore work from a session that ended abnormally."""
        info = find_recovery(self.recovery_dir)
        if info is None:
            clear_recovery(self.recovery_dir)  # removes a damaged file, if any
            return
        name = info.project_path.name if info.project_path else "an unsaved project"
        answer = QMessageBox.question(
            self,
            "Recover unsaved work?",
            "Vocalis Analyzer did not close normally last time.\n\n"
            f"Unsaved changes to {name} (autosaved {info.saved_at}) were found. "
            "Do you want to restore them?\n\n"
            "If you choose No, these changes are deleted.",
        )
        if answer == Yes:
            self.restore_recovery(info)
        else:
            clear_recovery(self.recovery_dir)

    def restore_recovery(self, info: RecoveryInfo) -> None:
        self._set_project(info.project, info.project_path, dirty=True)
        self.statusBar().showMessage(
            "Recovered your unsaved work. Save the project to keep it.", 8000
        )

    # ----- help --------------------------------------------------------------

    def show_getting_started(self) -> None:
        box = QMessageBox(self)
        box.setWindowTitle("Getting Started")
        box.setTextFormat(Qt.TextFormat.RichText)
        box.setText(GETTING_STARTED)
        box.exec()

    def open_demo_recording(self) -> None:
        if not self._confirm_discard():
            return
        try:
            path = write_demo(self.data_dir / "demo-vocal.wav")
        except (OSError, RuntimeError) as exc:  # soundfile raises RuntimeError
            self._show_error(
                "Could not create the demo recording",
                f"The demo file could not be written ({exc}). "
                "Check that there is free disk space.",
            )
            return
        if self.import_audio_file(path):
            self.statusBar().showMessage(
                "Demo recording loaded (three test tones). Click Analyze to continue.",
                8000,
            )

    # ----- window ------------------------------------------------------------

    def closeEvent(self, event) -> None:
        if self._progress is not None:
            self.statusBar().showMessage(
                "Please wait until the analysis finishes.", 5000
            )
            event.ignore()  # the analysis thread is still running
        elif self._confirm_discard():
            self.player.stop()
            clear_recovery(self.recovery_dir)
            event.accept()
        else:
            event.ignore()
