"""Entry point for the desktop application."""

import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from vocalis_analyzer.gui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Vocalis Analyzer")
    window = MainWindow()
    window.show()
    # Ask about recovered work once the window is visible
    QTimer.singleShot(0, window.check_recovery)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
