"""Audio loading for Vocalis Analyzer (WAV, FLAC, MP3)."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

SUPPORTED_EXTENSIONS = (".wav", ".flac", ".mp3")


class AudioError(Exception):
    """Audio file cannot be used. The message is meant for end users."""


@dataclass(eq=False)
class Audio:
    samples: np.ndarray  # mono, float32, range about -1.0 to 1.0
    sample_rate: int
    path: Path

    @property
    def duration(self) -> float:
        return len(self.samples) / self.sample_rate


def load_audio(path: str | Path) -> Audio:
    """Load an audio file and convert it to mono float32.

    Raises AudioError with a user-friendly message for missing, unsupported,
    empty or corrupted files.
    """
    path = Path(path)
    if not path.is_file():
        raise AudioError(
            f"File not found: {path}. Check that it was not moved or deleted."
        )
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise AudioError(
            f"Unsupported format '{path.suffix}'. Please use a WAV, FLAC or MP3 file."
        )
    if path.stat().st_size == 0:
        raise AudioError(f"The file {path.name} is empty (0 bytes).")

    try:
        data, sample_rate = sf.read(path, dtype="float32", always_2d=True)
    except RuntimeError as exc:  # soundfile's LibsndfileError is a RuntimeError
        raise AudioError(
            f"Could not read {path.name}. The file may be corrupted; "
            "try exporting it again from your audio editor."
        ) from exc

    if data.shape[0] == 0:
        raise AudioError(f"The file {path.name} contains no audio.")

    mono = data.mean(axis=1).astype(np.float32)
    return Audio(samples=mono, sample_rate=int(sample_rate), path=path)


def is_silent(audio: Audio, threshold_db: float = -50.0) -> bool:
    """Return True if the loudest sample is below threshold_db (dBFS)."""
    peak = float(np.max(np.abs(audio.samples)))
    return peak < 10 ** (threshold_db / 20)
