import os

import numpy as np
import pytest
import soundfile as sf

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SAMPLE_RATE = 22050


@pytest.fixture
def make_sine():
    """Return a function that generates a sine wave as float32 samples."""

    def _make(freq: float, seconds: float, amplitude: float = 0.5):
        t = np.arange(int(seconds * SAMPLE_RATE)) / SAMPLE_RATE
        return (amplitude * np.sin(2 * np.pi * freq * t)).astype(np.float32)

    return _make


@pytest.fixture
def write_audio(tmp_path):
    """Return a function that writes samples to a file in a temp folder."""

    def _write(name: str, samples, sample_rate: int = SAMPLE_RATE, **kwargs):
        path = tmp_path / name
        sf.write(path, samples, sample_rate, **kwargs)
        return path

    return _write
