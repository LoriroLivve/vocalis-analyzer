"""Command-line interface: `vocalis analyze` and `vocalis export`."""

import argparse
import sys
from importlib.metadata import version
from pathlib import Path

from vocalis_analyzer.core.audio import AudioError
from vocalis_analyzer.core.export_common import ExportError
from vocalis_analyzer.core.model import AnalysisSettings, Project, TimeSignature
from vocalis_analyzer.core.notes import is_low_confidence
from vocalis_analyzer.core.pipeline import (
    OUT_OF_MEMORY_MESSAGE,
    export_project,
    run_analysis,
)
from vocalis_analyzer.core.pitch import AnalysisError
from vocalis_analyzer.core.project_io import (
    PROJECT_EXTENSION,
    ProjectError,
    load_project,
    save_project,
)

# Errors caused by user input or files. ValueError comes from invalid settings
# (for example --tempo 0), which the data model rejects.
USER_ERRORS = (AudioError, AnalysisError, ProjectError, ExportError, ValueError)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vocalis",
        description="Turn an isolated vocal recording into editable notes "
        "and export them for VOCALOID4 (VSQX) or as MIDI.",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {version('vocalis-analyzer')}"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    defaults = AnalysisSettings()
    analyze = sub.add_parser("analyze", help="analyze a vocal recording into a project")
    analyze.add_argument(
        "audio", type=Path, help="isolated vocal recording (WAV/FLAC/MP3)"
    )
    analyze.add_argument(
        "-o", "--output", type=Path, help="project file (default: next to the audio)"
    )
    analyze.add_argument(
        "--overwrite", action="store_true", help="replace an existing project file"
    )
    analyze.add_argument("--tempo", type=float, default=120.0, help="tempo in BPM")
    analyze.add_argument(
        "--first-beat", type=float, default=0.0, help="time of beat 1, in seconds"
    )
    analyze.add_argument(
        "--time-signature", default="4/4", help="for example 4/4 or 3/4"
    )
    analyze.add_argument(
        "--fmin", type=float, default=defaults.fmin_hz, help="lowest pitch (Hz)"
    )
    analyze.add_argument(
        "--fmax", type=float, default=defaults.fmax_hz, help="highest pitch (Hz)"
    )
    analyze.add_argument(
        "--threshold",
        type=float,
        default=defaults.voicing_threshold,
        help="voicing threshold 0-1",
    )
    analyze.add_argument(
        "--min-note",
        type=float,
        default=defaults.min_note_length,
        help="minimum note length (s)",
    )
    analyze.add_argument(
        "--smoothing",
        type=int,
        default=defaults.smoothing,
        help="smoothing window (frames)",
    )
    analyze.set_defaults(handler=cmd_analyze)

    export = sub.add_parser(
        "export", help="export a project to VSQX (VOCALOID4) or MIDI"
    )
    export.add_argument("project", type=Path, help="project file (.vocalis)")
    export.add_argument("output", type=Path, help="output file (.vsqx or .mid)")
    export.set_defaults(handler=cmd_export)
    return parser


def parse_time_signature(text: str) -> TimeSignature:
    try:
        numerator, denominator = (int(part) for part in text.split("/"))
    except ValueError as exc:
        raise ValueError(
            f"Invalid time signature '{text}'. Use a form like 4/4 or 3/4."
        ) from exc
    return TimeSignature(numerator, denominator)


def cmd_analyze(args: argparse.Namespace) -> int:
    project = Project(
        audio_path=str(args.audio.resolve()),
        tempo_bpm=args.tempo,
        first_beat_offset=args.first_beat,
        time_signature=parse_time_signature(args.time_signature),
        settings=AnalysisSettings(
            fmin_hz=args.fmin,
            fmax_hz=args.fmax,
            voicing_threshold=args.threshold,
            min_note_length=args.min_note,
            smoothing=args.smoothing,
        ),
    )
    output = args.output or args.audio.with_suffix(PROJECT_EXTENSION)
    if output.exists() and not args.overwrite:
        raise ProjectError(
            f"{output} already exists and may contain your edits. Use -o to choose "
            "another file name, or --overwrite to replace it."
        )
    try:
        run_analysis(project, progress=_print_progress)
    finally:
        print(file=sys.stderr)  # end the progress line
    save_project(project, output)

    low = sum(is_low_confidence(note) for note in project.notes)
    print(f"Detected {len(project.notes)} notes ({low} low-confidence).")
    if not project.notes:
        print(
            "No singing was detected. Check that this is an isolated vocal recording."
        )
    print(f"Project saved to {output}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    project = load_project(args.project)
    warnings = export_project(project, args.output)
    print(f"Exported to {args.output}")
    for warning in warnings:
        print(f"Warning: {warning}")
    return 0


def _print_progress(fraction: float) -> None:
    print(f"\rAnalyzing... {fraction:4.0%}", end="", file=sys.stderr, flush=True)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except USER_ERRORS as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except MemoryError:
        print(f"Error: {OUT_OF_MEMORY_MESSAGE}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
