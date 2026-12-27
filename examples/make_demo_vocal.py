"""Create a short test "vocal" recording for the usage example in the README.

It sings three pure tones, C3, E3 and G3 (VOCALOID naming, MIDI 60/64/67), with short
pauses between them. Real singing is more complex, but this file lets anyone try the
whole workflow without needing a (copyrighted) recording.

Usage:
    uv run python examples/make_demo_vocal.py demo.wav
"""

import sys

import numpy as np
import soundfile as sf

SAMPLE_RATE = 22050
NOTES_HZ = (261.63, 329.63, 392.00)  # C3, E3, G3 in VOCALOID naming
NOTE_SECONDS = 0.6
PAUSE_SECONDS = 0.25


def make_demo() -> np.ndarray:
    t = np.arange(int(NOTE_SECONDS * SAMPLE_RATE)) / SAMPLE_RATE
    pause = np.zeros(int(PAUSE_SECONDS * SAMPLE_RATE))
    parts = []
    for freq in NOTES_HZ:
        parts += [0.5 * np.sin(2 * np.pi * freq * t), pause]
    return np.concatenate(parts).astype(np.float32)


def main() -> int:
    path = sys.argv[1] if len(sys.argv) > 1 else "demo.wav"
    sf.write(path, make_demo(), SAMPLE_RATE)
    print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
