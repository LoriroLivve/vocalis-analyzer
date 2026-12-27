from pathlib import Path

from vocalis_analyzer.core.model import Note, Project
from vocalis_analyzer.core.recovery import (
    RECOVERY_FILE,
    clear_recovery,
    default_recovery_dir,
    find_recovery,
    write_recovery,
)


def sample_project():
    return Project(tempo_bpm=101.0, notes=[Note(0.0, 0.5, 60, lyric="さ")])


def test_round_trip_with_project_path(tmp_path):
    project_path = tmp_path / "song.vocalis"
    write_recovery(sample_project(), project_path, tmp_path / "rec")
    info = find_recovery(tmp_path / "rec")
    assert info.project == sample_project()
    assert info.project_path == project_path
    assert info.saved_at  # a timestamp is stored


def test_round_trip_unsaved_project(tmp_path):
    write_recovery(sample_project(), None, tmp_path)
    assert find_recovery(tmp_path).project_path is None


def test_nothing_to_recover(tmp_path):
    assert find_recovery(tmp_path) is None


def test_damaged_recovery_file_is_ignored(tmp_path):
    (tmp_path / RECOVERY_FILE).write_text("{ broken", encoding="utf-8")
    assert find_recovery(tmp_path) is None
    (tmp_path / RECOVERY_FILE).write_text(
        '{"project": {"format": "x"}}', encoding="utf-8"
    )
    assert find_recovery(tmp_path) is None


def test_clear_recovery(tmp_path):
    write_recovery(sample_project(), None, tmp_path)
    clear_recovery(tmp_path)
    assert find_recovery(tmp_path) is None
    clear_recovery(tmp_path)  # clearing twice is not an error


def test_no_temporary_file_left(tmp_path):
    write_recovery(sample_project(), None, tmp_path)
    assert [p.name for p in tmp_path.iterdir()] == [RECOVERY_FILE]


def test_default_dir_respects_override(tmp_path, monkeypatch):
    monkeypatch.setenv("VOCALIS_RECOVERY_DIR", str(tmp_path / "x"))
    assert default_recovery_dir() == Path(tmp_path / "x")
