"""Project data model for Vocalis Analyzer.

All note and F0 times are stored in seconds. Musical time (ticks) is derived
from the project tempo, the first-beat offset and TICKS_PER_QUARTER.
F0 data (continuous pitch) and notes (discrete events) are kept separate.
"""

import math
from dataclasses import dataclass, field

TICKS_PER_QUARTER = 480
MIDI_MIN = 0
MIDI_MAX = 127
VALID_DENOMINATORS = (1, 2, 4, 8, 16, 32)


@dataclass
class F0Track:
    """Continuous pitch estimate, one value per analysis frame."""

    times: list[float] = field(default_factory=list)  # seconds
    frequencies: list[float | None] = field(default_factory=list)  # Hz, None = unvoiced
    confidence: list[float] = field(default_factory=list)  # 0.0 to 1.0

    def __post_init__(self) -> None:
        if not len(self.times) == len(self.frequencies) == len(self.confidence):
            raise ValueError("F0Track lists must all have the same length")
        voiced = [f for f in self.frequencies if f is not None]
        for value in (*self.times, *voiced, *self.confidence):
            if not isinstance(value, (int, float)):
                raise ValueError(f"F0Track values must be numbers, got {value!r}")


@dataclass
class Note:
    """One discrete note: start/end in seconds, pitch as a MIDI note number."""

    start: float
    end: float
    pitch: int
    lyric: str = ""
    confidence: float = 1.0

    def __post_init__(self) -> None:
        # float() and JSON also accept "nan" and "inf", which break drawing and export
        if not (math.isfinite(self.start) and math.isfinite(self.end)):
            raise ValueError("Note times must be ordinary numbers, for example 1.25")
        if not isinstance(self.pitch, int):
            raise ValueError(f"Note pitch must be a whole number, got {self.pitch}")
        if not isinstance(self.lyric, str):
            raise ValueError(f"Note lyric must be text, got {self.lyric}")
        if self.start < 0:
            raise ValueError(f"Note start must be >= 0, got {self.start}")
        if self.end <= self.start:
            raise ValueError("Note end must be after its start")
        if not MIDI_MIN <= self.pitch <= MIDI_MAX:
            raise ValueError(f"Note pitch must be 0-127, got {self.pitch}")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("Note confidence must be between 0 and 1")

    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass
class TimeSignature:
    numerator: int = 4
    denominator: int = 4

    def __post_init__(self) -> None:
        if not (isinstance(self.numerator, int) and isinstance(self.denominator, int)):
            raise ValueError("Time signature must use whole numbers, for example 4/4")
        if self.numerator < 1:
            raise ValueError("Time signature numerator must be >= 1")
        if self.denominator not in VALID_DENOMINATORS:
            raise ValueError(f"Denominator must be one of {VALID_DENOMINATORS}")


@dataclass
class AnalysisSettings:
    """Pitch-analysis settings (exposed in Advanced Mode)."""

    fmin_hz: float = 65.0  # about C2
    fmax_hz: float = 1047.0  # about C6
    voicing_threshold: float = 0.5
    min_note_length: float = 0.1  # seconds
    smoothing: int = 5  # median-filter window, in frames

    def __post_init__(self) -> None:
        if not 0 < self.fmin_hz < self.fmax_hz:
            raise ValueError("Pitch range must satisfy 0 < fmin < fmax")
        if not 0.0 <= self.voicing_threshold <= 1.0:
            raise ValueError("Voicing threshold must be between 0 and 1")
        if self.min_note_length <= 0:
            raise ValueError("Minimum note length must be positive")
        if self.smoothing < 1:
            raise ValueError("Smoothing window must be >= 1")


@dataclass
class Project:
    audio_path: str | None = None
    tempo_bpm: float = 120.0
    first_beat_offset: float = 0.0  # seconds from audio start to beat 1
    time_signature: TimeSignature = field(default_factory=TimeSignature)
    settings: AnalysisSettings = field(default_factory=AnalysisSettings)
    f0: F0Track | None = None
    notes: list[Note] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not (math.isfinite(self.tempo_bpm) and self.tempo_bpm > 0):
            raise ValueError("Tempo must be a positive number")
        if not (math.isfinite(self.first_beat_offset) and self.first_beat_offset >= 0):
            raise ValueError("First-beat offset must be a number >= 0")

    def seconds_to_ticks(self, seconds: float) -> int:
        """Convert audio time to ticks. Times before beat 1 give negative ticks."""
        beats = (seconds - self.first_beat_offset) * self.tempo_bpm / 60.0
        return round(beats * TICKS_PER_QUARTER)

    def ticks_to_seconds(self, ticks: int) -> float:
        beats = ticks / TICKS_PER_QUARTER
        return self.first_beat_offset + beats * 60.0 / self.tempo_bpm
