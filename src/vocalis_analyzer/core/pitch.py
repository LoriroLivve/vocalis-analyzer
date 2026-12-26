"""F0 (fundamental frequency) extraction using librosa's pYIN algorithm.

The audio is analyzed in chunks so long recordings can report progress.
Each chunk is analyzed with extra context on both sides, and only the frames
inside the chunk's own range are kept, so chunk boundaries do not affect frames.
"""

from collections.abc import Callable

import librosa
import numpy as np

from vocalis_analyzer.core.audio import Audio, is_silent
from vocalis_analyzer.core.model import AnalysisSettings, F0Track

ANALYSIS_SAMPLE_RATE = 22050
FRAME_LENGTH = 2048
HOP_LENGTH = 256  # about 11.6 ms per frame
MARGIN_FRAMES = FRAME_LENGTH // HOP_LENGTH  # extra context around each chunk
MIN_DURATION = 0.2  # seconds

ProgressCallback = Callable[[float], None]


class AnalysisError(Exception):
    """Analysis cannot run on this audio. The message is meant for end users."""


def extract_f0(
    audio: Audio,
    settings: AnalysisSettings,
    progress: ProgressCallback | None = None,
    chunk_seconds: float = 15.0,
) -> F0Track:
    """Estimate the F0 of every frame, with a confidence (voiced probability).

    Frames whose confidence is below settings.voicing_threshold are marked
    unvoiced (frequency None). progress, if given, is called with a value
    from 0.0 to 1.0 after each chunk.
    """
    if is_silent(audio):
        raise AnalysisError(
            "The recording is silent, so there is no singing to analyze. "
            "Check that you selected the right file."
        )
    if audio.duration < MIN_DURATION:
        raise AnalysisError(
            f"The recording is too short ({audio.duration:.2f} s). "
            f"Use a recording of at least {MIN_DURATION} seconds."
        )

    y = audio.samples
    if audio.sample_rate != ANALYSIS_SAMPLE_RATE:
        y = librosa.resample(
            y, orig_sr=audio.sample_rate, target_sr=ANALYSIS_SAMPLE_RATE
        )

    n_frames = 1 + len(y) // HOP_LENGTH
    chunk_frames = max(1, int(chunk_seconds * ANALYSIS_SAMPLE_RATE / HOP_LENGTH))
    f0 = np.empty(n_frames)
    prob = np.empty(n_frames)

    for first in range(0, n_frames, chunk_frames):
        last = min(first + chunk_frames, n_frames)
        seg_first = max(0, first - MARGIN_FRAMES)
        seg_start = seg_first * HOP_LENGTH
        seg_end = min(len(y), (last + MARGIN_FRAMES) * HOP_LENGTH)

        seg_f0, _, seg_prob = librosa.pyin(
            y[seg_start:seg_end],
            fmin=settings.fmin_hz,
            fmax=settings.fmax_hz,
            sr=ANALYSIS_SAMPLE_RATE,
            frame_length=FRAME_LENGTH,
            hop_length=HOP_LENGTH,
            fill_na=None,
        )
        f0[first:last] = seg_f0[first - seg_first : last - seg_first]
        prob[first:last] = seg_prob[first - seg_first : last - seg_first]
        if progress is not None:
            progress(last / n_frames)

    times = np.arange(n_frames) * HOP_LENGTH / ANALYSIS_SAMPLE_RATE
    voiced = (prob >= settings.voicing_threshold) & np.isfinite(f0)
    return F0Track(
        times=times.tolist(),
        frequencies=[float(f) if v else None for f, v in zip(f0, voiced, strict=True)],
        confidence=prob.tolist(),
    )
