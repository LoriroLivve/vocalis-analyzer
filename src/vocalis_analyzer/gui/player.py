"""Audio playback with a smooth position signal (wraps QMediaPlayer)."""

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

POSITION_INTERVAL_MS = 30


def format_time(seconds: float) -> str:
    """Format seconds for display, e.g. 65.3 -> '1:05.3'."""
    tenths = round(max(0.0, seconds) * 10)
    minutes, tenths = divmod(tenths, 600)
    return f"{minutes}:{tenths / 10:04.1f}"


class AudioPlayer(QObject):
    position_changed = Signal(float)  # seconds
    playing_changed = Signal(bool)
    error = Signal(str)  # user-facing message

    def __init__(self, parent=None):
        super().__init__(parent)
        self._output = QAudioOutput(self)
        self._player = QMediaPlayer(self)
        self._player.setAudioOutput(self._output)
        self._stop_at: float | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(POSITION_INTERVAL_MS)
        self._timer.timeout.connect(self._tick)
        self._player.playbackStateChanged.connect(self._on_state_changed)
        self._player.errorOccurred.connect(self._on_error)

    @property
    def position(self) -> float:
        return self._player.position() / 1000

    def is_playing(self) -> bool:
        return self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState

    def load(self, path: str | None) -> None:
        self.stop()
        self._player.setSource(QUrl.fromLocalFile(path) if path else QUrl())

    def play(self) -> None:
        self._stop_at = None
        self._player.play()

    def pause(self) -> None:
        self._player.pause()

    def toggle(self) -> None:
        if self.is_playing():
            self.pause()
        else:
            self.play()

    def stop(self) -> None:
        self._stop_at = None
        self._player.stop()
        self.position_changed.emit(0.0)

    def seek(self, seconds: float) -> None:
        self._player.setPosition(int(seconds * 1000))
        self.position_changed.emit(seconds)

    def play_range(self, start: float, end: float) -> None:
        """Play from start and pause automatically at end (one note)."""
        self.seek(start)
        self._stop_at = end
        self._player.play()

    def _tick(self) -> None:
        position = self.position
        if self._stop_at is not None and position >= self._stop_at:
            self._player.pause()
            self._stop_at = None
        self.position_changed.emit(position)

    def _on_state_changed(self, state) -> None:
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        if playing:
            self._timer.start()
        else:
            self._timer.stop()
            self.position_changed.emit(self.position)
        self.playing_changed.emit(playing)

    def _on_error(self, _error, message: str) -> None:
        self.error.emit(
            f"Audio playback failed: {message or 'unknown error'}. "
            "Check that your sound device is working."
        )
