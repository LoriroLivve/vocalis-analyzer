"""A short demo "vocal" recording, so new users can try the app without a file.

It sings three pure tones, C3, E3 and G3 (VOCALOID naming, MIDI 60/64/67), with
short pauses. Real singing is more complex, but the tones are enough to practise
every step: analyze, correct, add lyrics and export.
"""

from pathlib import Path

import numpy as np
import soundfile as sf

SAMPLE_RATE = 22050
NOTES_HZ = (261.63, 329.63, 392.00)  # C3, E3, G3 in VOCALOID naming
NOTE_SECONDS = 0.6
PAUSE_SECONDS = 0.25


def demo_samples() -> np.ndarray:
    t = np.arange(int(NOTE_SECONDS * SAMPLE_RATE)) / SAMPLE_RATE
    pause = np.zeros(int(PAUSE_SECONDS * SAMPLE_RATE))
    parts = []
    for freq in NOTES_HZ:
        parts += [0.5 * np.sin(2 * np.pi * freq * t), pause]
    return np.concatenate(parts).astype(np.float32)


def write_demo(path: str | Path) -> Path:
    """Write the demo recording as WAV, creating the folder; return its path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(path, demo_samples(), SAMPLE_RATE)
    return path
