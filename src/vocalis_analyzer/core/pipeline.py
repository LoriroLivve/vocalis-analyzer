"""High-level workflow steps shared by the CLI and the GUI."""

from pathlib import Path

from vocalis_analyzer.core.audio import load_audio
from vocalis_analyzer.core.export_common import ExportError
from vocalis_analyzer.core.midi_export import export_midi
from vocalis_analyzer.core.model import Project
from vocalis_analyzer.core.notes import extract_notes
from vocalis_analyzer.core.pitch import AnalysisError, ProgressCallback, extract_f0

MIDI_EXTENSIONS = (".mid", ".midi")


def run_analysis(project: Project, progress: ProgressCallback | None = None) -> None:
    """Analyze the project's audio and replace its F0 data and notes."""
    if project.audio_path is None:
        raise AnalysisError(
            "No audio file is selected. Import a vocal recording first."
        )
    audio = load_audio(project.audio_path)
    project.f0 = extract_f0(audio, project.settings, progress)
    project.notes = extract_notes(project.f0, project.settings)


def export_project(project: Project, path: str | Path) -> None:
    """Export to the format given by the file extension."""
    suffix = Path(path).suffix.lower()
    if suffix in MIDI_EXTENSIONS:
        export_midi(project, path)
    else:
        raise ExportError(
            f"Unsupported export format '{suffix}'. Use .mid for a MIDI file."
        )
