"""Dialog for typing a lyric line, with a live preview of the syllables."""

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QPlainTextEdit,
    QVBoxLayout,
)

from vocalis_analyzer.core.lyrics import split_syllables

PREVIEW_LIMIT = 40
INTRO = (
    "Type the lyrics. They are split into syllables, one per note, and given "
    "to the notes in order, starting at the selected note.\n"
    "Japanese: type kana, for example さくらさくら. "
    "Other languages: separate syllables with spaces or hyphens, e.g. sa-ku-ra."
)


class LyricsDialog(QDialog):
    def __init__(self, note_count: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Enter Lyrics")
        self.resize(520, 320)
        self._note_count = note_count

        intro = QLabel(INTRO)
        intro.setWordWrap(True)
        self.text = QPlainTextEdit()
        self.text.setPlaceholderText("さくら さくら やよいのそらは")
        self.preview = QLabel()
        self.preview.setWordWrap(True)
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(intro)
        layout.addWidget(self.text)
        layout.addWidget(self.preview)
        layout.addWidget(self.buttons)

        self.text.textChanged.connect(self._update_preview)
        self._update_preview()

    def syllables(self) -> list[str]:
        return split_syllables(self.text.toPlainText())

    def _update_preview(self) -> None:
        syllables = self.syllables()
        ok_button = self.buttons.button(QDialogButtonBox.StandardButton.Ok)
        ok_button.setEnabled(bool(syllables))
        if not syllables:
            self.preview.setText("No syllables yet.")
            return
        shown = " | ".join(syllables[:PREVIEW_LIMIT])
        if len(syllables) > PREVIEW_LIMIT:
            shown += " | ..."
        text = f"{len(syllables)} syllables for {self._note_count} notes:  {shown}"
        extra = len(syllables) - self._note_count
        if extra > 0:
            text += (
                f"\nThe last {extra} syllable(s) will not fit. Add or select more notes"
            )
        self.preview.setText(text)
