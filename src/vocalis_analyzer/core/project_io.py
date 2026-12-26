"""Saving and loading Vocalis projects as UTF-8 JSON files (.vocalis)."""

import contextlib
import json
import os
from dataclasses import asdict
from pathlib import Path

from vocalis_analyzer.core.model import (
    AnalysisSettings,
    F0Track,
    Note,
    Project,
    TimeSignature,
)

PROJECT_EXTENSION = ".vocalis"
FORMAT_NAME = "vocalis-project"
FORMAT_VERSION = 1


class ProjectError(Exception):
    """A project cannot be saved or loaded. The message is meant for end users."""


def save_project(project: Project, path: str | Path) -> None:
    """Save atomically: write a temporary file, then replace the target."""
    path = Path(path)
    data = project_to_dict(project, path.parent)
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)
    except OSError as exc:
        with contextlib.suppress(OSError):
            tmp.unlink(missing_ok=True)
        raise ProjectError(
            f"Could not save the project to {path}. Check that the folder "
            "exists and that you have permission to write there."
        ) from exc


def load_project(path: str | Path) -> Project:
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ProjectError(f"Project file not found: {path}.") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise ProjectError(
            f"Could not read {path.name}. The file may be damaged."
        ) from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ProjectError(
            f"{path.name} is not a valid project file (it may be damaged)."
        ) from exc
    return project_from_dict(data, path.parent)


def missing_audio(project: Project) -> bool:
    """True if the project refers to an audio file that does not exist."""
    return project.audio_path is not None and not Path(project.audio_path).is_file()


def project_to_dict(project: Project, project_dir: Path | None = None) -> dict:
    return {
        "format": FORMAT_NAME,
        "version": FORMAT_VERSION,
        "audio_path": _audio_path_for_file(project.audio_path, project_dir),
        "tempo_bpm": project.tempo_bpm,
        "first_beat_offset": project.first_beat_offset,
        "time_signature": asdict(project.time_signature),
        "settings": asdict(project.settings),
        "f0": None if project.f0 is None else asdict(project.f0),
        "notes": [asdict(note) for note in project.notes],
    }


def project_from_dict(data: dict, project_dir: Path | None = None) -> Project:
    if not isinstance(data, dict) or data.get("format") != FORMAT_NAME:
        raise ProjectError("This is not a Vocalis Analyzer project file.")
    version = data.get("version")
    if not isinstance(version, int) or version < 1:
        raise ProjectError("The project file has an invalid version number.")
    if version > FORMAT_VERSION:
        raise ProjectError(
            "This project was saved by a newer version of Vocalis Analyzer. "
            "Please update the application to open it."
        )
    try:
        f0 = data.get("f0")
        return Project(
            audio_path=_resolve_audio_path(data.get("audio_path"), project_dir),
            tempo_bpm=float(data["tempo_bpm"]),
            first_beat_offset=float(data["first_beat_offset"]),
            time_signature=TimeSignature(**data["time_signature"]),
            settings=AnalysisSettings(**data["settings"]),
            f0=None if f0 is None else F0Track(**f0),
            notes=[Note(**note) for note in data["notes"]],
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ProjectError(
            f"The project file is damaged or incomplete ({exc})."
        ) from exc


def _audio_path_for_file(audio_path: str | None, project_dir: Path | None):
    """Store the audio path relative to the project folder when possible."""
    if audio_path is None or project_dir is None:
        return audio_path
    try:
        return Path(os.path.relpath(audio_path, project_dir)).as_posix()
    except ValueError:  # on Windows: audio and project are on different drives
        return str(audio_path)


def _resolve_audio_path(stored, project_dir: Path | None) -> str | None:
    if stored is None:
        return None
    if not isinstance(stored, str):
        raise ValueError("audio_path must be a string")
    path = Path(stored)
    if not path.is_absolute() and project_dir is not None:
        path = project_dir / path
    return str(path.resolve())
