import numpy as np
import pytest

from vocalis_analyzer.core.waveform import compute_peaks


def test_peaks_of_simple_array():
    mins, maxs = compute_peaks(np.array([0.0, 1.0, -1.0, 2.0]), 2)
    assert list(mins) == [0.0, -1.0]
    assert list(maxs) == [1.0, 2.0]


def test_peaks_of_sine_match_amplitude(make_sine):
    mins, maxs = compute_peaks(make_sine(440, 1.0, amplitude=0.5), 100)
    assert maxs.max() == pytest.approx(0.5, abs=0.01)
    assert mins.min() == pytest.approx(-0.5, abs=0.01)


def test_more_bins_than_samples():
    mins, maxs = compute_peaks(np.array([0.1, 0.2, 0.3]), 10)
    assert len(mins) == len(maxs) == 10


def test_empty_samples():
    mins, maxs = compute_peaks(np.array([], np.float32), 5)
    assert list(mins) == list(maxs) == [0.0] * 5


def test_invalid_bins():
    with pytest.raises(ValueError):
        compute_peaks(np.zeros(10), 0)
