"""Autosave and crash recovery.

While a project has unsaved changes, the app regularly writes it to a recovery
file. A normal save, discard or exit deletes that file. If it still exists when
the app starts, the previous session ended abnormally (a crash, power cut or
forced restart), so the user is offered the unsaved work back.
"""

import contextlib
import json
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from platformdirs import user_data_path

from vocalis_analyzer.core.model import Project
from vocalis_analyzer.core.project_io import (
    ProjectError,
    project_from_dict,
    project_to_dict,
)

RECOVERY_FILE = "autosave.json"
ENV_OVERRIDE = "VOCALIS_RECOVERY_DIR"  # used by the tests


@dataclass
class RecoveryInfo:
    project: Project
    project_path: Path | None  # None if the project was never saved
    saved_at: str  # e.g. "2026-12-27 16:05:00"


def default_recovery_dir() -> Path:
    override = os.environ.get(ENV_OVERRIDE)
    if override:
        return Path(override)
    return user_data_path("Vocalis Analyzer", appauthor=False) / "recovery"


def write_recovery(
    project: Project, project_path: Path | None, directory: Path
) -> None:
    """Write the recovery file atomically. Raises OSError if it cannot be written."""
    directory.mkdir(parents=True, exist_ok=True)
    data = {
        "saved_at": datetime.now().isoformat(sep=" ", timespec="seconds"),
        "project_path": None if project_path is None else str(project_path),
        "project": project_to_dict(project),  # absolute audio path
    }
    target = directory / RECOVERY_FILE
    tmp = target.with_name(target.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, target)


def find_recovery(directory: Path) -> RecoveryInfo | None:
    """Return the recovered work, or None if there is none or it is damaged."""
    path = directory / RECOVERY_FILE
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        project = project_from_dict(data["project"])
        project_path = data.get("project_path")
        return RecoveryInfo(
            project=project,
            project_path=Path(project_path) if project_path else None,
            saved_at=str(data.get("saved_at", "")),
        )
    except (OSError, ValueError, KeyError, TypeError, ProjectError):
        return None  # a damaged recovery file cannot be used


def clear_recovery(directory: Path) -> None:
    with contextlib.suppress(OSError):
        (directory / RECOVERY_FILE).unlink(missing_ok=True)
