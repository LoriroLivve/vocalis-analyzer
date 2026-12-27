import xml.etree.ElementTree as ET

import mido
import numpy as np
import pytest

from vocalis_analyzer.cli.main import main
from vocalis_analyzer.core.model import Note, Project
from vocalis_analyzer.core.pipeline import run_analysis
from vocalis_analyzer.core.pitch import AnalysisError
from vocalis_analyzer.core.project_io import load_project, save_project


@pytest.fixture
def vocal_file(make_sine, write_audio):
    """A3 (220 Hz, MIDI 57), a short pause, then E4 (330 Hz, MIDI 64)."""
    samples = np.concatenate(
        [
            make_sine(220, 0.6),
            np.zeros(int(0.3 * 22050), np.float32),
            make_sine(330, 0.6),
        ]
    )
    return write_audio("vocal.wav", samples)


def test_analyze_then_export(vocal_file, tmp_path, capsys):
    project_path = tmp_path / "song.vocalis"
    assert (
        main(["analyze", str(vocal_file), "-o", str(project_path), "--tempo", "100"])
        == 0
    )
    assert "Detected 2 notes" in capsys.readouterr().out

    project = load_project(project_path)
    assert [n.pitch for n in project.notes] == [57, 64]
    assert project.tempo_bpm == 100.0
    assert project.f0 is not None

    midi_path = tmp_path / "song.mid"
    assert main(["export", str(project_path), str(midi_path)]) == 0
    note_ons = [m for m in mido.MidiFile(midi_path).tracks[1] if m.type == "note_on"]
    assert [m.note for m in note_ons] == [57, 64]


def test_default_output_is_next_to_audio(vocal_file):
    assert main(["analyze", str(vocal_file)]) == 0
    assert vocal_file.with_suffix(".vocalis").is_file()


@pytest.fixture
def edited_project(vocal_file):
    """A project next to the audio that the user has already edited."""
    path = vocal_file.with_suffix(".vocalis")
    save_project(Project(notes=[Note(0.0, 0.5, 60, lyric="さ")]), path)
    return path


def test_analyze_refuses_to_replace_an_existing_project(
    vocal_file, edited_project, capsys
):
    before = edited_project.read_bytes()
    assert main(["analyze", str(vocal_file)]) == 1
    assert "--overwrite" in capsys.readouterr().err  # the message says what to do
    assert edited_project.read_bytes() == before


def test_analyze_replaces_an_existing_project_when_asked(vocal_file, edited_project):
    assert main(["analyze", str(vocal_file), "--overwrite"]) == 0
    assert [n.pitch for n in load_project(edited_project).notes] == [57, 64]


def test_missing_audio(tmp_path, capsys):
    assert main(["analyze", str(tmp_path / "nope.wav")]) == 1
    assert "Error: File not found" in capsys.readouterr().err


def test_silent_audio(write_audio, capsys):
    path = write_audio("silent.wav", np.zeros(22050, np.float32))
    assert main(["analyze", str(path)]) == 1
    assert "silent" in capsys.readouterr().err


@pytest.mark.parametrize(
    "extra",
    [["--time-signature", "four"], ["--time-signature", "3/5"], ["--tempo", "0"]],
)
def test_invalid_settings(vocal_file, capsys, extra):
    assert main(["analyze", str(vocal_file), *extra]) == 1
    assert "Error:" in capsys.readouterr().err


def test_export_unsupported_format(vocal_file, tmp_path, capsys):
    main(["analyze", str(vocal_file), "-o", str(tmp_path / "p.vocalis")])
    capsys.readouterr()
    assert main(["export", str(tmp_path / "p.vocalis"), str(tmp_path / "out.xyz")]) == 1
    assert "Unsupported export format" in capsys.readouterr().err


def test_export_reports_notes_that_were_left_out(tmp_path, capsys):
    project_path = tmp_path / "song.vocalis"
    save_project(Project(notes=[Note(0.0, 0.5, 60), Note(0.0, 0.5, 64)]), project_path)
    assert main(["export", str(project_path), str(tmp_path / "song.mid")]) == 0
    output = capsys.readouterr().out
    assert "1 note(s) were not exported" in output
    assert "Exported 2 notes" not in output  # only one note is in the file


def test_no_command_is_usage_error():
    with pytest.raises(SystemExit) as exc_info:
        main([])
    assert exc_info.value.code == 2


def test_run_analysis_requires_audio():
    with pytest.raises(AnalysisError, match="No audio file"):
        run_analysis(Project())


def test_export_vsqx(vocal_file, tmp_path):
    project_path = tmp_path / "song.vocalis"
    main(["analyze", str(vocal_file), "-o", str(project_path)])
    out = tmp_path / "song.vsqx"
    assert main(["export", str(project_path), str(out)]) == 0
    root = ET.parse(out).getroot()
    assert root.tag.endswith("vsq4")
