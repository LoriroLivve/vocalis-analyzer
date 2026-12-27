"""Runs analysis in a background thread so the window stays responsive."""

from PySide6.QtCore import QObject, Signal, Slot

from vocalis_analyzer.core.audio import AudioError
from vocalis_analyzer.core.model import AnalysisSettings, Project
from vocalis_analyzer.core.pipeline import OUT_OF_MEMORY_MESSAGE, run_analysis
from vocalis_analyzer.core.pitch import AnalysisError


class AnalysisWorker(QObject):
    """Analyzes one audio file. Meant to be moved to a QThread."""

    progress = Signal(float)  # 0.0 to 1.0
    finished = Signal(object)  # a Project holding the new F0 data and notes
    failed = Signal(str)  # user-facing error message

    def __init__(self, audio_path: str, settings: AnalysisSettings):
        super().__init__()
        self._audio_path = audio_path
        self._settings = settings

    @Slot()
    def run(self) -> None:
        project = Project(audio_path=self._audio_path, settings=self._settings)
        try:
            run_analysis(project, progress=self.progress.emit)
        except (AudioError, AnalysisError) as exc:
            self.failed.emit(str(exc))
        except MemoryError:
            self.failed.emit(OUT_OF_MEMORY_MESSAGE)
        except Exception as exc:
            self.failed.emit(f"Unexpected error during analysis: {exc}")
        else:
            self.finished.emit(project)
