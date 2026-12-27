"""Tempo, first-beat and time-signature controls."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)

from vocalis_analyzer.core.model import Project, TimeSignature

COMMON_TIME_SIGNATURES = ("4/4", "3/4", "2/4", "6/8", "12/8", "2/2")


class MusicSettingsBar(QWidget):
    changed = Signal()  # the user changed tempo, first beat or time signature
    use_playhead_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.tempo = QDoubleSpinBox()
        self.tempo.setRange(20.0, 300.0)
        self.tempo.setDecimals(2)
        self.tempo.setSuffix(" BPM")
        self.tempo.setKeyboardTracking(False)  # report only after Enter/focus out
        self.tempo.setToolTip(
            "Song speed in beats per minute. Used for the grid, snapping and export."
        )

        self.first_beat = QDoubleSpinBox()
        self.first_beat.setRange(0.0, 3600.0)
        self.first_beat.setDecimals(3)
        self.first_beat.setSingleStep(0.01)
        self.first_beat.setSuffix(" s")
        self.first_beat.setKeyboardTracking(False)
        self.first_beat.setToolTip(
            "Where the first beat of bar 1 is in the recording, in seconds."
        )

        self.playhead_button = QPushButton("Use Playhead")
        self.playhead_button.setToolTip(
            "Play the song, pause exactly on the first strong beat, then click "
            "here to set beat 1 to that position."
        )

        self.time_signature = QComboBox()
        self.time_signature.addItems(COMMON_TIME_SIGNATURES)
        self.time_signature.setToolTip("Beats per bar, for example 4/4 or 3/4.")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel("Tempo:"))
        layout.addWidget(self.tempo)
        layout.addSpacing(12)
        layout.addWidget(QLabel("Beat 1 at:"))
        layout.addWidget(self.first_beat)
        layout.addWidget(self.playhead_button)
        layout.addSpacing(12)
        layout.addWidget(QLabel("Time signature:"))
        layout.addWidget(self.time_signature)
        layout.addStretch()

        self.tempo.valueChanged.connect(lambda *_: self.changed.emit())
        self.first_beat.valueChanged.connect(lambda *_: self.changed.emit())
        self.time_signature.currentTextChanged.connect(lambda *_: self.changed.emit())
        self.playhead_button.clicked.connect(
            lambda *_: self.use_playhead_requested.emit()
        )

    def set_values(self, project: Project) -> None:
        """Show a project's settings without emitting `changed`."""
        widgets = (self.tempo, self.first_beat, self.time_signature)
        for widget in widgets:
            widget.blockSignals(True)
        try:
            self.tempo.setValue(project.tempo_bpm)
            self.first_beat.setValue(project.first_beat_offset)
            ts = project.time_signature
            text = f"{ts.numerator}/{ts.denominator}"
            if self.time_signature.findText(text) < 0:  # e.g. 5/4 set via the CLI
                self.time_signature.addItem(text)
            self.time_signature.setCurrentText(text)
        finally:
            for widget in widgets:
                widget.blockSignals(False)

    def values(self) -> tuple[float, float, TimeSignature]:
        numerator, denominator = (
            int(part) for part in self.time_signature.currentText().split("/")
        )
        return (
            self.tempo.value(),
            self.first_beat.value(),
            TimeSignature(numerator, denominator),
        )

    def set_first_beat(self, seconds: float) -> None:
        self.first_beat.setValue(round(seconds, 3))
