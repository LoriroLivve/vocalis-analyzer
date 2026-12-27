"""Editable table model for the project's notes.

Edits go through a NoteEditor, so every change can be undone.
"""

from PySide6.QtCore import QAbstractTableModel, Qt, Signal
from PySide6.QtGui import QColor

from vocalis_analyzer.core.editing import NoteEditor
from vocalis_analyzer.core.notes import is_low_confidence, midi_to_name, name_to_midi

COL_START, COL_END, COL_NOTE, COL_LYRIC, COL_CONFIDENCE = range(5)
HEADERS = ("Start (s)", "End (s)", "Note", "Lyric", "Confidence")
HEADER_TIPS = (
    "When the note starts. Editing it moves the note and keeps its length.",
    "When the note ends. Editing it changes the note's length.",
    "Pitch in VOCALOID naming, for example C3, F#3, Bb4, or a MIDI number (60 = C3).",
    "The syllable sung on this note.",
    "How sure the analysis is. Notes you edit count as checked (1.00).",
)
EDITABLE_COLUMNS = {COL_START, COL_END, COL_NOTE, COL_LYRIC}
LOW_CONFIDENCE_BACKGROUND = QColor(255, 236, 179)  # light yellow
LOW_CONFIDENCE_TEXT = QColor(0, 0, 0)
LOW_CONFIDENCE_TIP = "Uncertain note: listen to it and correct it if needed."


def _parse_seconds(text: str) -> float:
    try:
        return float(text)
    except ValueError:
        raise ValueError(
            f"'{text}' is not a time. Enter seconds, for example 1.25."
        ) from None


class NoteTableModel(QAbstractTableModel):
    edited = Signal(int)  # row of the edited note (rows are re-sorted by time)
    edit_failed = Signal(str)  # user-facing error message

    def __init__(self, parent=None):
        super().__init__(parent)
        self._editor: NoteEditor | None = None

    def set_editor(self, editor: NoteEditor) -> None:
        self.beginResetModel()
        self._editor = editor
        self.endResetModel()

    def refresh(self) -> None:
        """Redraw after the notes changed outside the table (undo, delete...)."""
        self.beginResetModel()
        self.endResetModel()

    @property
    def _notes(self):
        return [] if self._editor is None else self._editor.notes

    def rowCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self._notes)

    def columnCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(HEADERS)

    def flags(self, index):
        flags = super().flags(index)
        if index.isValid() and index.column() in EDITABLE_COLUMNS:
            flags |= Qt.ItemFlag.ItemIsEditable
        return flags

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        note = self._notes[index.row()]
        column = index.column()
        roles = Qt.ItemDataRole
        if role in (roles.DisplayRole, roles.EditRole):
            if column == COL_NOTE:
                name = midi_to_name(note.pitch)
                return name if role == roles.EditRole else f"{name} ({note.pitch})"
            if column == COL_START:
                return f"{note.start:.3f}"
            if column == COL_END:
                return f"{note.end:.3f}"
            if column == COL_LYRIC:
                return note.lyric
            return f"{note.confidence:.2f}"
        if is_low_confidence(note):
            if role == roles.BackgroundRole:
                return LOW_CONFIDENCE_BACKGROUND
            if role == roles.ForegroundRole:
                return LOW_CONFIDENCE_TEXT
            if role == roles.ToolTipRole:
                return LOW_CONFIDENCE_TIP
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation != Qt.Orientation.Horizontal:
            return None
        if role == Qt.ItemDataRole.DisplayRole:
            return HEADERS[section]
        if role == Qt.ItemDataRole.ToolTipRole:
            return HEADER_TIPS[section]
        return None

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if role != Qt.ItemDataRole.EditRole or self._editor is None:
            return False
        if not index.isValid():
            return False
        row, column, text = index.row(), index.column(), str(value).strip()
        if text == self.data(index, role):
            # The cell was opened but not changed. Applying its text anyway would
            # round the time to 3 decimals and mark the note as checked.
            return True
        editor = self._editor
        try:
            if column == COL_START:
                new_row = editor.move_note(row, _parse_seconds(text))
            elif column == COL_END:
                new_row = editor.update_note(
                    row, "Change note end", end=_parse_seconds(text)
                )
            elif column == COL_NOTE:
                new_row = editor.update_note(
                    row, "Change pitch", pitch=name_to_midi(text)
                )
            elif column == COL_LYRIC:
                new_row = editor.update_note(row, "Edit lyric", lyric=text)
            else:
                return False
        except ValueError as exc:
            self.edit_failed.emit(str(exc))
            return False
        self.edited.emit(new_row)
        return True
