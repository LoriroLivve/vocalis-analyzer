"""Reliability cases from the specification's Test D."""

import stat

import numpy as np
import pytest

from vocalis_analyzer.cli.main import main
from vocalis_analyzer.core.audio import load_audio
from vocalis_analyzer.core.export_common import ExportError
from vocalis_analyzer.core.model import AnalysisSettings, Note, Project
from vocalis_analyzer.core.notes import extract_notes
from vocalis_analyzer.core.pipeline import export_project
from vocalis_analyzer.core.pitch import extract_f0


def test_noise_is_mostly_not_detected_as_singing(write_audio):
    """Unreliable pitch: random noise must not crash and gives few voiced frames."""
    rng = np.random.default_rng(seed=0)  # fixed seed: the same noise every run
    noise = (0.2 * rng.standard_normal(22050 * 2)).astype(np.float32)
    audio = load_audio(write_audio("noise.wav", noise))
    track = extract_f0(audio, AnalysisSettings())
    voiced = sum(f is not None for f in track.frequencies)
    assert voiced < 0.3 * len(track.frequencies)
    notes = extract_notes(track, AnalysisSettings())  # must not fail either
    assert all(0 <= note.pitch <= 127 for note in notes)


@pytest.mark.parametrize("suffix", [".mid", ".vsqx"])
def test_export_to_read_only_file_fails_cleanly(tmp_path, suffix):
    """Failed export: a locked file gives a clear error and stays unchanged."""
    target = tmp_path / f"locked{suffix}"
    target.write_bytes(b"old content")
    target.chmod(stat.S_IREAD)
    try:
        with pytest.raises(ExportError, match="Could not write"):
            export_project(Project(notes=[Note(0.0, 0.5, 60)]), target)
        assert target.read_bytes() == b"old content"
    finally:
        target.chmod(stat.S_IREAD | stat.S_IWRITE)  # so pytest can clean up


def test_out_of_memory_is_reported_by_cli(make_sine, write_audio, monkeypatch, capsys):
    """Insufficient resources: a clear message instead of a crash."""
    path = write_audio("vocal.wav", make_sine(220, 1.0))

    def no_memory(*args, **kwargs):
        raise MemoryError

    monkeypatch.setattr("vocalis_analyzer.cli.main.run_analysis", no_memory)
    assert main(["analyze", str(path)]) == 1
    assert "not enough memory" in capsys.readouterr().err
