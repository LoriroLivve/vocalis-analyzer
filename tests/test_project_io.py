import json
import shutil

import pytest

from vocalis_analyzer.core.model import (
    AnalysisSettings,
    F0Track,
    Note,
    Project,
    TimeSignature,
)
from vocalis_analyzer.core.project_io import (
    ProjectError,
    load_project,
    missing_audio,
    save_project,
)


@pytest.fixture
def project_dir(tmp_path):
    """A folder with audio/vocal.wav and a full project that refers to it."""
    folder = tmp_path / "my-cover"
    (folder / "audio").mkdir(parents=True)
    audio = folder / "audio" / "vocal.wav"
    audio.write_bytes(b"placeholder")  # project I/O never reads the audio
    project = Project(
        audio_path=str(audio.resolve()),
        tempo_bpm=101.0,
        first_beat_offset=0.25,
        time_signature=TimeSignature(3, 4),
        settings=AnalysisSettings(smoothing=7, min_note_length=0.08),
        f0=F0Track([0.0, 0.01, 0.02], [220.0, None, 221.5], [0.9, 0.2, 0.85]),
        notes=[
            Note(0.0, 0.5, 60, lyric="さ", confidence=0.8),
            Note(0.5, 1.0, 62, lyric="くら"),
        ],
    )
    return folder, project


def test_round_trip_preserves_everything(project_dir):
    folder, project = project_dir
    path = folder / "song.vocalis"
    save_project(project, path)
    assert load_project(path) == project


def test_file_is_utf8_with_readable_lyrics(project_dir):
    folder, project = project_dir
    path = folder / "song.vocalis"
    save_project(project, path)
    assert "さ".encode() in path.read_bytes()


def test_audio_path_stored_relative(project_dir):
    folder, project = project_dir
    path = folder / "song.vocalis"
    save_project(project, path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["audio_path"] == "audio/vocal.wav"


def test_moving_project_folder_keeps_audio_link(project_dir, tmp_path):
    folder, project = project_dir
    save_project(project, folder / "song.vocalis")
    moved = shutil.copytree(folder, tmp_path / "moved")
    loaded = load_project(moved / "song.vocalis")
    assert not missing_audio(loaded)
    assert loaded.audio_path.startswith(str(moved.resolve()))


def test_missing_audio_still_opens(project_dir):
    folder, project = project_dir
    save_project(project, folder / "song.vocalis")
    (folder / "audio" / "vocal.wav").unlink()
    loaded = load_project(folder / "song.vocalis")
    assert missing_audio(loaded)
    assert loaded.notes == project.notes


def test_empty_project_round_trip(tmp_path):
    path = tmp_path / "empty.vocalis"
    save_project(Project(), path)
    loaded = load_project(path)
    assert loaded == Project()
    assert not missing_audio(loaded)


def test_save_overwrites_and_leaves_no_temp_file(project_dir):
    folder, project = project_dir
    path = folder / "song.vocalis"
    save_project(project, path)
    project.tempo_bpm = 140.0
    save_project(project, path)
    assert load_project(path).tempo_bpm == 140.0
    assert list(folder.glob("*.tmp")) == []


def test_save_to_missing_folder_fails_cleanly(tmp_path):
    with pytest.raises(ProjectError, match="Could not save"):
        save_project(Project(), tmp_path / "no-such-folder" / "song.vocalis")


def test_load_missing_file(tmp_path):
    with pytest.raises(ProjectError, match="not found"):
        load_project(tmp_path / "nope.vocalis")


def write_json(tmp_path, data, raw=None):
    path = tmp_path / "bad.vocalis"
    path.write_text(raw if raw is not None else json.dumps(data), encoding="utf-8")
    return path


def valid_dict(tmp_path):
    path = tmp_path / "ok.vocalis"
    save_project(Project(notes=[Note(0.0, 1.0, 60)]), path)
    return json.loads(path.read_text(encoding="utf-8"))


def test_not_json(tmp_path):
    with pytest.raises(ProjectError, match="not a valid project"):
        load_project(write_json(tmp_path, None, raw="{ this is not json"))


def test_wrong_format(tmp_path):
    with pytest.raises(ProjectError, match="not a Vocalis"):
        load_project(write_json(tmp_path, {"format": "something-else"}))


def test_newer_version(tmp_path):
    data = valid_dict(tmp_path)
    data["version"] = 999
    with pytest.raises(ProjectError, match="newer version"):
        load_project(write_json(tmp_path, data))


def test_missing_field(tmp_path):
    data = valid_dict(tmp_path)
    del data["notes"]
    with pytest.raises(ProjectError, match="damaged or incomplete"):
        load_project(write_json(tmp_path, data))


@pytest.mark.parametrize(
    "bad_note",
    [
        {"start": 0.0, "end": 1.0, "pitch": 200},
        {"start": 1.0, "end": 0.5, "pitch": 60},
        {"start": 0.0, "end": 1.0},
        {"start": 0.0, "end": 1.0, "pitch": 60.0},
        {"start": 0.0, "end": 1.0, "pitch": 60, "lyric": None},
        {"start": 0.0, "end": float("inf"), "pitch": 60},
        "not a note",
    ],
)
def test_invalid_note_data(tmp_path, bad_note):
    data = valid_dict(tmp_path)
    data["notes"] = [bad_note]
    with pytest.raises(ProjectError, match="damaged or incomplete"):
        load_project(write_json(tmp_path, data))
