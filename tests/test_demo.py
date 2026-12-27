import pytest

from vocalis_analyzer.core.audio import load_audio
from vocalis_analyzer.core.demo import write_demo
from vocalis_analyzer.core.model import Project
from vocalis_analyzer.core.pipeline import run_analysis


def test_demo_recording_gives_c3_e3_g3(tmp_path):
    path = write_demo(tmp_path / "new-folder" / "demo.wav")
    assert load_audio(path).duration == pytest.approx(2.55, abs=0.01)
    project = Project(audio_path=str(path))
    run_analysis(project)
    assert [note.pitch for note in project.notes] == [60, 64, 67]
