"""Entry point for the desktop application."""

import sys

from PySide6.QtWidgets import QApplication

from vocalis_analyzer.gui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Vocalis Analyzer")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
