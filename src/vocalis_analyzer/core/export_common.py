"""Shared export logic: converting notes from seconds to ticks."""

from dataclasses import dataclass

from vocalis_analyzer.core.model import TICKS_PER_QUARTER, Project, TimeSignature


class ExportError(Exception):
    """Export failed. The message is meant for end users."""


@dataclass(frozen=True)
class TickNote:
    start: int  # ticks
    length: int  # ticks
    pitch: int
    lyric: str


def bar_ticks(time_signature: TimeSignature) -> int:
    """Number of ticks in one bar, e.g. 4/4 -> 1920, 3/4 -> 1440."""
    return (
        time_signature.numerator * TICKS_PER_QUARTER * 4 // time_signature.denominator
    )


def notes_to_ticks(project: Project) -> list[TickNote]:
    """Convert the project's notes to ticks for export.

    - Notes are sorted by start time.
    - If notes start before beat 1 (a pickup), everything is shifted later by
      whole bars so that no note has a negative position.
    - Overlapping notes are trimmed so each note ends where the next begins.
    - Notes shorter than one tick are dropped.
    """
    raw = sorted(
        (
            (project.seconds_to_ticks(n.start), project.seconds_to_ticks(n.end), n)
            for n in project.notes
        ),
        key=lambda item: (item[0], item[2].pitch),
    )
    if not raw:
        return []

    bar = bar_ticks(project.time_signature)
    shift = max(0, -(raw[0][0] // bar)) * bar

    result = []
    for i, (start, end, note) in enumerate(raw):
        if i + 1 < len(raw):
            end = min(end, raw[i + 1][0])
        if end <= start:
            continue
        result.append(TickNote(start + shift, end - start, note.pitch, note.lyric))
    return result
