# Test plan and evidence

**English** | [简体中文](zh-CN/test-plan.md) | [日本語](ja/test-plan.md)

How each acceptance test of the project's requirements (Tests A to E) is covered.
The requirements document itself is not part of this repository, so each test is
summarized in its heading here.

## Test A — Non-AI core workflow
- **Automated:** `tests/test_workflow.py` runs import → analysis → editing with
  undo/redo → lyrics → tempo and time signature → save → reopen → MIDI and VSQX export.
- **GUI:** `tests/test_gui.py` covers the same steps through the window (offscreen).
- **Manual:** checked with a 21-second isolated vocal sample (see below).
- **Demo recording:** `tests/test_demo.py` checks that the built-in demo gives the
  notes C3, E3 and G3 promised in the README.
- **VOCALOID4:** exported VSQX opened and played in VOCALOID4 Editor 4.0.0.3,
  see [vocaloid4-test.md](vocaloid4-test.md).

## Test B — Beginner usability
- Tested with a person who had not used the app before, see
  [usability-test.md](usability-test.md). All tasks were completed without help;
  the missing first-launch guidance found in the test was fixed
  (Getting Started guide and demo recording).

## Test C — Optional AI functionality
- Not applicable: no AI features exist yet (planned after the course).
  The application has no AI dependency; all tests run without models or a GPU.

## Test D — Reliability and error handling
| Case | Test |
|---|---|
| Unsupported audio format | `test_audio.py::test_unsupported_format` |
| Corrupted audio file | `test_audio.py::test_corrupted_file` |
| Empty audio file | `test_audio.py::test_empty_file`, `test_wav_with_no_frames` |
| Silent recording | `test_pitch.py::test_silent_audio_rejected`, `test_cli.py::test_silent_audio` |
| Unreliable pitch | `test_reliability.py::test_noise_is_mostly_not_detected_as_singing` |
| Missing source audio | `test_project_io.py::test_missing_audio_still_opens` |
| Invalid or corrupted project file | `test_project_io.py` (not JSON, wrong format, newer version, missing field) |
| Invalid note data | `test_project_io.py::test_invalid_note_data`, `test_model.py`, `test_editing.py` |
| Missing optional AI model | Not applicable (no AI features yet) |
| Insufficient system resources | `test_reliability.py::test_out_of_memory_is_reported_by_cli`, `test_gui.py::test_worker_reports_out_of_memory` |
| Failed export | `test_reliability.py::test_export_to_read_only_file_fails_cleanly`, `test_*_export.py::test_unwritable_path` |
| Crash during editing | `test_recovery.py`, `test_gui.py` (autosave and recovery) |

## Test E — Automated testing and CI
- `uv run pytest` runs all tests; GitHub Actions runs Ruff and pytest on every push
  and pull request (`.github/workflows/ci.yml`).

## Manual performance check
- Recording: 3 min 41 s isolated vocal, WAV
- Analysis time on an Intel Core i7 (11th gen) laptop: about 62 s
  (about 3.5x faster than real time; the progress bar updates during analysis)
- Editing (drag, resize, undo, lyrics) stays responsive with 555 notes: yes
- Windows app (PyInstaller, onedir): 392 MB, starts without Python installed

## Known gaps
**Code coverage** (`uv run pytest --cov=vocalis_analyzer --cov-branch`, 335 tests):
**87 %** of statements and branches overall.

| Part | Coverage | Not covered |
|---|---|---|
| `core` (analysis, editing, files, export) | 89–100 %, most modules 100 % | a few rare file-system error paths in `project_io` and `recovery` |
| `cli` | 95 % | 2 statements |
| `gui` widgets | 86–100 % | some mouse and keyboard paths |
| `gui/main_window.py` | 73 % | dialog-driven paths (file dialogs, confirmations), which tests cannot click |
| `gui/player.py` | 61 % | real audio playback (needs a sound device) |
| `gui/app.py` | 0 % | application start-up; checked by hand every time the app starts |

What the tests do not cover, or cover only partly:
- **Transcription accuracy on real singing** is not measured systematically. The
  automated tests use generated tones with known pitches; real singing was checked
  with one recording (manual check and VOCALOID4 round trip). There is no labelled
  dataset of real singing in the tests.
- **Wide vibrato and repeated notes:** a vibrato wider than about 0.7 semitone can
  split one sung note into several notes or drop short pieces, and two syllables
  sung on the same pitch without a pause are merged into one note. This is a
  limitation of pitch-only note detection (there is no onset detection); the user
  corrects such notes by hand. It is listed under Limitations in the README.
- **Audio output:** tests cover the playback logic (position, seeking, playing one
  note) but not that sound actually reaches the speakers; this was checked by hand.
- **Mouse editing:** moving, clicking and double-clicking notes are tested; resizing
  by dragging and zooming were checked by hand only.
- **Windows app and VOCALOID4:** the PyInstaller build is created and its tests run on
  Windows in CI, but starting the app and opening exported files in VOCALOID4
  (commercial software) were checked by hand.
- **Platforms:** CI runs on Linux (Python 3.12 and 3.13) and Windows (release
  workflow); macOS is not tested.
- **Usability:** Test B was done with one participant.
