"""Waveform overview with playhead, highlighted note and click-to-seek."""

from PySide6.QtCore import QLineF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from vocalis_analyzer.core.audio import Audio
from vocalis_analyzer.core.waveform import compute_peaks

BACKGROUND = QColor(250, 250, 250)
WAVE_COLOR = QColor(70, 130, 180)
HIGHLIGHT_COLOR = QColor(255, 200, 0, 90)
PLAYHEAD_COLOR = QColor(220, 40, 40)
EMPTY_TEXT = "Import a vocal recording to see its waveform"


class WaveformView(QWidget):
    seek_requested = Signal(float)  # seconds

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(90)
        self.setToolTip("Click or drag to move the playback position")
        self._audio: Audio | None = None
        self._lines: list[QLineF] = []
        self._lines_size = (0, 0)
        self._position = 0.0
        self._highlight: tuple[float, float] | None = None

    def set_audio(self, audio: Audio | None) -> None:
        self._audio = audio
        self._lines_size = (0, 0)  # force the lines to be rebuilt
        self._position = 0.0
        self._highlight = None
        self.update()

    def set_position(self, seconds: float) -> None:
        self._position = seconds
        self.update()

    def set_highlight(self, span: tuple[float, float] | None) -> None:
        self._highlight = span
        self.update()

    def _x(self, seconds: float) -> float:
        return seconds / self._audio.duration * self.width()

    def _build_lines(self) -> None:
        width, height = self.width(), self.height()
        mins, maxs = compute_peaks(self._audio.samples, max(width, 1))
        peak = max(float(maxs.max()), float(-mins.min()), 1e-6)
        mid, scale = height / 2, (height / 2 - 2) / peak  # scale to fill height
        self._lines = [
            QLineF(x, mid - float(hi) * scale, x, mid - float(lo) * scale)
            for x, (lo, hi) in enumerate(zip(mins, maxs, strict=True))
        ]
        self._lines_size = (width, height)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), BACKGROUND)
        if self._audio is None or self._audio.duration <= 0:
            painter.setPen(Qt.GlobalColor.gray)
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, EMPTY_TEXT)
            return
        if self._lines_size != (self.width(), self.height()):
            self._build_lines()

        if self._highlight is not None:
            x0, x1 = self._x(self._highlight[0]), self._x(self._highlight[1])
            painter.fillRect(
                QRectF(x0, 0, max(x1 - x0, 1), self.height()), HIGHLIGHT_COLOR
            )
        painter.setPen(QPen(WAVE_COLOR, 1))
        painter.drawLines(self._lines)

        x = self._x(self._position)
        painter.setPen(QPen(PLAYHEAD_COLOR, 2))
        painter.drawLine(QLineF(x, 0, x, self.height()))

    def mousePressEvent(self, event) -> None:
        self._seek(event.position().x())

    def mouseMoveEvent(self, event) -> None:
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._seek(event.position().x())

    def _seek(self, x: float) -> None:
        if self._audio is None or self.width() == 0:
            return
        fraction = min(max(x / self.width(), 0.0), 1.0)
        self.seek_requested.emit(fraction * self._audio.duration)
