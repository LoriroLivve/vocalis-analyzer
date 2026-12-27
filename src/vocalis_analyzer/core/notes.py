"""Note extraction: turn a continuous F0 track into discrete notes.

1. Convert voiced frequencies (Hz) to MIDI pitch (fractional semitones).
2. Median-smooth the pitch inside each voiced region, which removes short
   spikes such as octave errors.
3. Split each region into notes wherever the pitch moves more than
   SPLIT_SEMITONES away from the current note's average pitch.
4. Drop notes shorter than the minimum note length.

A note's confidence is the average voiced probability of its frames.
Also contains note-name helpers (VOCALOID naming: MIDI 60 = C3).
"""

import re

import numpy as np
from scipy.ndimage import median_filter

from vocalis_analyzer.core.model import (
    MIDI_MAX,
    MIDI_MIN,
    AnalysisSettings,
    F0Track,
    Note,
)

SPLIT_SEMITONES = 0.7
LOW_CONFIDENCE = 0.7
NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

_NOTE_PATTERN = re.compile(r"^([A-Ga-g])([#b]?)(-?\d+)$")
_SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_ACCIDENTALS = {"": 0, "#": 1, "b": -1}


def hz_to_midi(freq):
    """Convert frequency in Hz to (fractional) MIDI pitch. 440 Hz = 69."""
    return 69 + 12 * np.log2(np.asarray(freq, dtype=float) / 440.0)


def midi_to_hz(pitch: float) -> float:
    """Convert a MIDI pitch to frequency in Hz. 69 = 440 Hz."""
    return 440.0 * 2 ** ((pitch - 69) / 12)


def is_low_confidence(note: Note) -> bool:
    return note.confidence < LOW_CONFIDENCE


def midi_to_name(pitch: int) -> str:
    """MIDI number to note name in VOCALOID/Yamaha naming: 60 -> 'C3', 72 -> 'C4'."""
    return f"{NOTE_NAMES[pitch % 12]}{pitch // 12 - 2}"


def name_to_midi(text: str) -> int:
    """Parse a VOCALOID note name ('C3' = 60, 'f#3', 'Bb4') or a MIDI number."""
    text = text.strip()
    if text.lstrip("-").isdigit():
        pitch = int(text)
    else:
        match = _NOTE_PATTERN.match(text)
        if match is None:
            raise ValueError(
                f"'{text}' is not a note. Use a name like C3, F#3 or Bb4, "
                "or a MIDI number from 0 to 127."
            )
        letter, accidental, octave = match.groups()
        pitch = (
            (int(octave) + 2) * 12
            + _SEMITONES[letter.upper()]
            + _ACCIDENTALS[accidental]
        )
    if not MIDI_MIN <= pitch <= MIDI_MAX:
        raise ValueError(f"Note '{text}' is outside the MIDI range 0-127.")
    return pitch


def extract_notes(f0: F0Track, settings: AnalysisSettings) -> list[Note]:
    """Convert an F0 track into a list of notes, sorted by start time."""
    if len(f0.times) < 2:
        return []

    times = np.asarray(f0.times, dtype=float)
    freqs = np.array(f0.frequencies, dtype=float)  # None becomes NaN
    conf = np.asarray(f0.confidence, dtype=float)
    frame = times[1] - times[0]

    voiced = np.isfinite(freqs) & (freqs > 0)
    midi = np.full_like(freqs, np.nan)
    midi[voiced] = hz_to_midi(freqs[voiced])

    notes = []
    for start, stop in _voiced_regions(voiced):
        smoothed = median_filter(
            midi[start:stop], size=settings.smoothing, mode="nearest"
        )
        for seg_start, seg_stop in _split_by_pitch(smoothed):
            first, last = start + seg_start, start + seg_stop - 1
            note_start = float(times[first])
            note_end = float(times[last] + frame)
            if note_end - note_start < settings.min_note_length:
                continue
            pitch = round(float(np.median(smoothed[seg_start:seg_stop])))
            notes.append(
                Note(
                    start=note_start,
                    end=note_end,
                    pitch=min(max(pitch, MIDI_MIN), MIDI_MAX),
                    confidence=float(np.clip(conf[first : last + 1].mean(), 0, 1)),
                )
            )
    return notes


def _voiced_regions(voiced: np.ndarray) -> list[tuple[int, int]]:
    """Return (start, stop) index pairs of runs of True values (stop exclusive)."""
    padded = np.concatenate([[False], voiced, [False]])
    edges = np.flatnonzero(padded[1:] != padded[:-1])
    return [(int(a), int(b)) for a, b in zip(edges[0::2], edges[1::2], strict=True)]


def _split_by_pitch(pitch: np.ndarray) -> list[tuple[int, int]]:
    """Split a pitch sequence where it jumps away from the running average."""
    segments = []
    seg_start = 0
    total = float(pitch[0])
    for i in range(1, len(pitch)):
        mean = total / (i - seg_start)
        if abs(pitch[i] - mean) > SPLIT_SEMITONES:
            segments.append((seg_start, i))
            seg_start = i
            total = 0.0
        total += float(pitch[i])
    segments.append((seg_start, len(pitch)))
    return segments
