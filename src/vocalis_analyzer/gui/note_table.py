"""Table model that shows the project's notes."""

from PySide6.QtCore import QAbstractTableModel, Qt
from PySide6.QtGui import QColor

from vocalis_analyzer.core.model import Note
from vocalis_analyzer.core.notes import is_low_confidence, midi_to_name

HEADERS = ("Start (s)", "End (s)", "Note", "Lyric", "Confidence")
LOW_CONFIDENCE_BACKGROUND = QColor(255, 236, 179)  # light yellow
LOW_CONFIDENCE_TEXT = QColor(0, 0, 0)
LOW_CONFIDENCE_TIP = "Uncertain note: listen to it and correct it if needed."


class NoteTableModel(QAbstractTableModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._notes: list[Note] = []

    def set_notes(self, notes: list[Note]) -> None:
        self.beginResetModel()
        self._notes = notes
        self.endResetModel()

    def rowCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self._notes)

    def columnCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(HEADERS)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        note = self._notes[index.row()]
        low = is_low_confidence(note)
        if role == Qt.ItemDataRole.DisplayRole:
            return (
                f"{note.start:.3f}",
                f"{note.end:.3f}",
                f"{midi_to_name(note.pitch)} ({note.pitch})",
                note.lyric,
                f"{note.confidence:.2f}",
            )[index.column()]
        if low and role == Qt.ItemDataRole.BackgroundRole:
            return LOW_CONFIDENCE_BACKGROUND
        if low and role == Qt.ItemDataRole.ForegroundRole:
            return LOW_CONFIDENCE_TEXT
        if low and role == Qt.ItemDataRole.ToolTipRole:
            return LOW_CONFIDENCE_TIP
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
        ):
            return HEADERS[section]
        return None
