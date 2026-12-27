"""Undoable editing of a project's notes and lyrics (no GUI code)."""

import copy
from collections.abc import Iterable
from dataclasses import replace

from vocalis_analyzer.core.model import TICKS_PER_QUARTER, Note, Project

NEW_NOTE_LENGTH = 0.5  # seconds
NEW_NOTE_PITCH = 60  # C4
CHECKED_FIELDS = {"start", "end", "pitch"}
SNAP_TICKS = TICKS_PER_QUARTER // 4  # a 16th note


def snap_to_grid(
    project: Project, seconds: float, grid_ticks: int = SNAP_TICKS
) -> float:
    """Move a time to the nearest grid line (default: 16th notes)."""
    ticks = project.seconds_to_ticks(seconds)
    return project.ticks_to_seconds(round(ticks / grid_ticks) * grid_ticks)


class NoteEditor:
    """Applies edits to project.notes and keeps an undo/redo history.

    Each edit replaces project.notes with a new list sorted by time and saves
    the previous list. Undo and redo swap these saved lists back and forth.
    Notes are never modified in place; dataclasses.replace() creates a new
    Note, which re-runs validation, so an invalid edit raises ValueError
    and changes nothing.
    """

    def __init__(self, project: Project, max_history: int = 200):
        self.project = project
        self.max_history = max_history
        self._undo: list[tuple[str, list[Note]]] = []
        self._redo: list[tuple[str, list[Note]]] = []

    @property
    def notes(self) -> list[Note]:
        return self.project.notes

    # ----- history -----------------------------------------------------------

    def can_undo(self) -> bool:
        return bool(self._undo)

    def can_redo(self) -> bool:
        return bool(self._redo)

    def undo_text(self) -> str:
        return self._undo[-1][0] if self._undo else ""

    def redo_text(self) -> str:
        return self._redo[-1][0] if self._redo else ""

    def undo(self) -> bool:
        if not self._undo:
            return False
        description, notes = self._undo.pop()
        self._redo.append((description, self.project.notes))
        self.project.notes = notes
        return True

    def redo(self) -> bool:
        if not self._redo:
            return False
        description, notes = self._redo.pop()
        self._undo.append((description, self.project.notes))
        self.project.notes = notes
        return True

    # ----- edits -------------------------------------------------------------

    def update_note(self, index: int, description: str, **changes) -> int:
        """Change fields of one note. Returns the note's row after re-sorting."""
        old = self.project.notes[index]
        if replace(old, **changes) == old:
            return index  # nothing actually changed: no history entry
        if CHECKED_FIELDS & changes.keys() and "confidence" not in changes:
            changes["confidence"] = 1.0  # the user has checked this note
        new = replace(old, **changes)
        notes = self._copy_notes()
        notes[index] = new
        self._commit(description, notes)
        return self._index_of(new)

    def move_note(self, index: int, start: float) -> int:
        """Move a note to a new start time, keeping its length."""
        duration = self.project.notes[index].duration
        return self.update_note(index, "Move note", start=start, end=start + duration)

    def add_note(self, note: Note) -> int:
        """Add a note. Returns its row."""
        self._commit("Add note", [*self._copy_notes(), note])
        return self._index_of(note)

    def add_note_after(self, index: int | None) -> int:
        """Add a note after the given row (or after the last note if None)."""
        if index is None:
            start = self.notes[-1].end if self.notes else 0.0
            pitch = self.notes[-1].pitch if self.notes else NEW_NOTE_PITCH
        else:
            start = self.notes[index].end
            pitch = self.notes[index].pitch
        return self.add_note(Note(start, start + NEW_NOTE_LENGTH, pitch))

    def delete_notes(self, indices: Iterable[int]) -> None:
        drop = set(indices)
        if not drop:
            return
        description = "Delete note" if len(drop) == 1 else f"Delete {len(drop)} notes"
        kept = [copy.copy(n) for i, n in enumerate(self.notes) if i not in drop]
        self._commit(description, kept)

    def set_lyrics(self, rows: list[int], syllables: list[str]) -> tuple[int, int]:
        """Give syllables to rows in order, as one undo step.

        Returns (number assigned, number left over because there were too few rows).
        """
        pairs = list(zip(rows, syllables, strict=False))  # stops at the shorter list
        if not pairs:
            return 0, len(syllables)
        notes = self._copy_notes()
        for row, syllable in pairs:
            notes[row] = replace(notes[row], lyric=syllable)
        self._commit("Enter lyrics", notes)
        return len(pairs), len(syllables) - len(pairs)

    # ----- helpers -----------------------------------------------------------

    def _copy_notes(self) -> list[Note]:
        return [copy.copy(note) for note in self.project.notes]

    def _commit(self, description: str, notes: list[Note]) -> None:
        self._undo.append((description, self.project.notes))
        if len(self._undo) > self.max_history:
            self._undo.pop(0)
        self._redo.clear()
        self.project.notes = sorted(notes, key=lambda n: (n.start, n.pitch))

    def _index_of(self, note: Note) -> int:
        return next(i for i, n in enumerate(self.project.notes) if n is note)
