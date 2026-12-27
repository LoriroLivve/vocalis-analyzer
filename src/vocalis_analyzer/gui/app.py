"""Entry point for the desktop application."""

import contextlib
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from vocalis_analyzer.gui.main_window import MainWindow

FIRST_RUN_MARKER = "getting-started-shown"


def _on_startup(window: MainWindow) -> None:
    """Show the guide on the very first launch, then check for recovered work."""
    marker = window.data_dir / FIRST_RUN_MARKER
    if not marker.exists():
        window.show_getting_started()
        with contextlib.suppress(OSError):  # not being able to remember is harmless
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.touch()
    window.check_recovery()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Vocalis Analyzer")
    window = MainWindow()
    window.show()
    QTimer.singleShot(0, lambda: _on_startup(window))  # after the window appears
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
