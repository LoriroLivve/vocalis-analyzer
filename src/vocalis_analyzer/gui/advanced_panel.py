"""Advanced Mode panel: pitch-analysis settings and re-analysis."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from vocalis_analyzer.core.model import AnalysisSettings
from vocalis_analyzer.core.notes import hz_to_midi, midi_to_hz, midi_to_name

LOWEST_CHOICE, HIGHEST_CHOICE = 24, 96  # C0 to C6 in VOCALOID naming


class AdvancedPanel(QGroupBox):
    reanalyze_requested = Signal()

    def __init__(self, parent=None):
        super().__init__("Advanced analysis settings", parent)

        self.lowest = self._note_combo(
            "Lowest note the singer reaches. Lower it for deep voices; raise it "
            "if low noise is detected as notes."
        )
        self.highest = self._note_combo(
            "Highest note the singer reaches. Raise it for very high voices; "
            "lower it if notes jump up an octave by mistake."
        )
        self.threshold = QDoubleSpinBox()
        self.threshold.setRange(0.05, 0.95)
        self.threshold.setSingleStep(0.05)
        self.threshold.setDecimals(2)
        self.threshold.setToolTip(
            "How sure the analysis must be that a moment is singing. Lower it if "
            "quiet or breathy notes are missing; raise it if noise becomes notes."
        )
        self.min_length = QSpinBox()
        self.min_length.setRange(20, 2000)
        self.min_length.setSingleStep(10)
        self.min_length.setSuffix(" ms")
        self.min_length.setToolTip(
            "Shorter notes are ignored. Lower it for fast songs; raise it if "
            "you get many tiny notes."
        )
        self.smoothing = QSpinBox()
        self.smoothing.setRange(1, 31)
        self.smoothing.setSuffix(" frames")
        self.smoothing.setToolTip(
            "Smooths the pitch curve before notes are made (1 frame is about "
            "12 ms). Raise it if notes split into many small pieces."
        )
        self.reanalyze_button = QPushButton("Re-analyze with These Settings")
        self.defaults_button = QPushButton("Restore Defaults")

        form = QFormLayout()
        form.addRow("Lowest note:", self.lowest)
        form.addRow("Highest note:", self.highest)
        form.addRow("Voicing threshold:", self.threshold)
        form.addRow("Minimum note length:", self.min_length)
        form.addRow("Smoothing:", self.smoothing)
        buttons = QHBoxLayout()
        buttons.addWidget(self.reanalyze_button)
        buttons.addWidget(self.defaults_button)
        buttons.addStretch()
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addLayout(buttons)

        self.reanalyze_button.clicked.connect(
            lambda *_: self.reanalyze_requested.emit()
        )
        self.defaults_button.clicked.connect(
            lambda *_: self.set_values(AnalysisSettings())
        )
        self.set_values(AnalysisSettings())

    @staticmethod
    def _note_combo(tip: str) -> QComboBox:
        combo = QComboBox()
        for midi in range(LOWEST_CHOICE, HIGHEST_CHOICE + 1):
            combo.addItem(f"{midi_to_name(midi)}  ({midi_to_hz(midi):.0f} Hz)", midi)
        combo.setToolTip(tip)
        return combo

    @staticmethod
    def _select_note(combo: QComboBox, hz: float) -> None:
        midi = round(float(hz_to_midi(hz)))
        midi = min(max(midi, LOWEST_CHOICE), HIGHEST_CHOICE)
        combo.setCurrentIndex(combo.findData(midi))

    def set_values(self, settings: AnalysisSettings) -> None:
        self._select_note(self.lowest, settings.fmin_hz)
        self._select_note(self.highest, settings.fmax_hz)
        self.threshold.setValue(settings.voicing_threshold)
        self.min_length.setValue(round(settings.min_note_length * 1000))
        self.smoothing.setValue(settings.smoothing)

    def settings(self) -> AnalysisSettings:
        """The settings in the fields. Raises ValueError if they are invalid."""
        low, high = self.lowest.currentData(), self.highest.currentData()
        if low >= high:
            raise ValueError("The lowest note must be below the highest note.")
        return AnalysisSettings(
            fmin_hz=midi_to_hz(low),
            fmax_hz=midi_to_hz(high),
            voicing_threshold=self.threshold.value(),
            min_note_length=self.min_length.value() / 1000,
            smoothing=self.smoothing.value(),
        )
