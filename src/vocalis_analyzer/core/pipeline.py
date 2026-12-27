"""High-level workflow steps shared by the CLI and the GUI."""

from pathlib import Path

from vocalis_analyzer.core.audio import load_audio
from vocalis_analyzer.core.export_common import ExportError, notes_to_ticks
from vocalis_analyzer.core.midi_export import export_midi
from vocalis_analyzer.core.model import Project
from vocalis_analyzer.core.notes import extract_notes
from vocalis_analyzer.core.pitch import AnalysisError, ProgressCallback, extract_f0
from vocalis_analyzer.core.vsqx_export import export_vsqx

MIDI_EXTENSIONS = (".mid", ".midi")
VSQX_EXTENSIONS = (".vsqx",)


def run_analysis(project: Project, progress: ProgressCallback | None = None) -> None:
    """Analyze the project's audio and replace its F0 data and notes."""
    if project.audio_path is None:
        raise AnalysisError(
            "No audio file is selected. Import a vocal recording first."
        )
    audio = load_audio(project.audio_path)
    project.f0 = extract_f0(audio, project.settings, progress)
    project.notes = extract_notes(project.f0, project.settings)


def export_project(project: Project, path: str | Path) -> list[str]:
    """Export by file extension. Returns warnings for the user (may be empty)."""
    suffix = Path(path).suffix.lower()
    if suffix in VSQX_EXTENSIONS:
        warnings = export_vsqx(project, path).warnings()
    elif suffix in MIDI_EXTENSIONS:
        export_midi(project, path)
        warnings = []
    else:
        raise ExportError(
            f"Unsupported export format '{suffix}'. "
            "Use .vsqx for VOCALOID4 or .mid for a MIDI file."
        )
    dropped = len(project.notes) - len(notes_to_ticks(project))
    if dropped:
        warnings.append(
            f"{dropped} note(s) were not exported because another note starts at the "
            "same time. Move or delete one of them and export again."
        )
    return warnings


OUT_OF_MEMORY_MESSAGE = (
    "There is not enough memory to analyze this recording. Close other programs, "
    "or split the recording into shorter parts, and try again."
)
