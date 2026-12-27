"""Waveform peaks for drawing: min/max sample value per display column."""

import numpy as np


def compute_peaks(samples: np.ndarray, bins: int) -> tuple[np.ndarray, np.ndarray]:
    """Split samples into `bins` equal slices; return each slice's min and max.

    Used to draw a waveform: one vertical line per pixel column, from the
    slice's minimum to its maximum.
    """
    if bins <= 0:
        raise ValueError("bins must be positive")
    if len(samples) == 0:
        return np.zeros(bins, np.float32), np.zeros(bins, np.float32)
    edges = np.linspace(0, len(samples), bins + 1).astype(int)
    starts = np.minimum(edges[:-1], len(samples) - 1)
    # reduceat computes min/max of samples[starts[i]:starts[i+1]] for each i
    mins = np.minimum.reduceat(samples, starts)
    maxs = np.maximum.reduceat(samples, starts)
    return mins, maxs
