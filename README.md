# Vocalis Analyzer

**English** | [简体中文](README.zh-CN.md) | [日本語](README.ja.md)

[![CI](https://github.com/LoriroLivve/vocalis-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/LoriroLivve/vocalis-analyzer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)

**Turn a recorded singing voice into editable notes and lyrics, and open them in VOCALOID4.**

Vocalis Analyzer is a desktop application for people who make VOCALOID covers. You import
an isolated vocal recording, the app detects the sung notes, you correct them in a piano
roll and enter the lyrics, and you export a VOCALOID4 project file (VSQX) or a MIDI file.
Everything runs on an ordinary CPU, offline, without AI models.

![Vocalis Analyzer main window](docs/screenshot-main.png)

---

## 1. Introduction

### The problem
To make a VOCALOID cover of an existing song, you need the melody as notes: every pitch,
when it starts, how long it lasts, and which syllable is sung on it. Transcribing this by
ear and typing it into VOCALOID note by note takes hours, and it is hard for people
without music-production experience.

### What Vocalis Analyzer does
- Detects the singer's pitch over time with a proven CPU algorithm (pYIN) and turns it into
  notes.
- Shows the notes on top of the measured pitch curve, so you can see at a glance which
  notes are right and which need correcting. Uncertain notes are marked in orange.
- Lets you correct notes with the mouse, type lyrics, and set tempo and time signature.
- Exports a **VSQX file for VOCALOID4** (with Japanese lyrics and phonemes) or a **MIDI file**.

### Target users
VOCALOID users who want to recreate the vocal line of a song, especially beginners who
cannot transcribe music by ear. No programming, terminal or music-theory knowledge is needed
for the basic workflow.

### What it does not do
It does not separate vocals from a full song, and it does not recognize lyrics
automatically. See [Limitations](#limitations).

---

## 2. Features

| Step | What you can do |
|---|---|
| **Import** | WAV, FLAC or MP3; clear messages for unsupported, damaged, empty or silent files |
| **Analyze** | One click; runs in the background with a progress bar; works without a GPU |
| **Review** | Waveform with playback, piano roll with notes and the measured pitch curve, note table; uncertain notes in orange; play a single note to check it by ear |
| **Correct** | Drag notes to move them, drag the right edge to resize, double-click to add; edit any value in the table; snap to a 16th-note grid; undo and redo for every edit |
| **Lyrics** | Type a whole line such as `さくらさくら` and it is split into syllables and given to the notes in order; or edit one note's lyric |
| **Music settings** | Tempo, position of beat 1 ("Use Playhead" button), time signature; the grid follows the music |
| **Export** | VSQX for VOCALOID4 (primary) or MIDI with lyrics, tempo and time signature |
| **Projects** | Save and reopen everything; autosave every minute and recovery after a crash |
| **Advanced Mode** | *View → Advanced Mode*: pitch range, voicing threshold, minimum note length and smoothing, then re-analyze. Hidden by default so beginners are not distracted |
| **Command line** | `vocalis analyze` and `vocalis export` for scripts and batch work |

### Typical use case
1. You have an isolated vocal recording of a song (for example an official "a cappella"
   track, or a vocal track you separated with another tool).
2. Import it and click **Analyze**. After about a quarter of the song's length, the notes
   appear.
3. Set the song's **tempo** and **beat 1**, so the bar lines match the music.
4. Listen to the orange notes with **Play Note** (key **P**) and fix the wrong ones by dragging.
5. Select the first note and use **Enter Lyrics** to type the lyrics.
6. **Export** a VSQX file and open it in VOCALOID4. The melody and lyrics are already there;
   you only add expression.

---

## 3. Installation and running

### For users: Windows app (no Python needed)

**Requirements:** Windows 10 or 11 (64-bit), 8 GB RAM recommended. No GPU and no internet
connection needed after downloading.

1. Open the [Releases page](https://github.com/LoriroLivve/vocalis-analyzer/releases) and
   download `VocalisAnalyzer-windows-x64.zip` from the latest release.
2. Unzip it to a folder of your choice (for example `Documents\VocalisAnalyzer`).
3. Double-click `VocalisAnalyzer.exe`.

**First launch notes**
- Windows may show *"Windows protected your PC"*, because the app is not signed with a paid
  certificate. Click **More info → Run anyway**.
- The **first analysis** takes a little longer, because the pitch-detection code is compiled
  on first use. Later analyses are faster.
- The app folder is about 400 MB. To uninstall, delete the folder.

### For developers and reviewers: from source (Windows, Linux, macOS)

**Requirements:** [uv](https://docs.astral.sh/uv/) and Git. uv installs the correct Python
version (3.12) automatically.

```bash
git clone https://github.com/LoriroLivve/vocalis-analyzer.git
cd vocalis-analyzer
uv sync                          # creates .venv with the exact versions from uv.lock
uv run vocalis-gui               # start the desktop app
uv run vocalis --help            # command-line tool
```

While developing, start the GUI with `uv run python -m vocalis_analyzer.gui.app` to see
error messages in the terminal.

On Linux, Qt needs some system libraries (on Ubuntu: `libegl1 libgl1 libxkbcommon0
libfontconfig1 libdbus-1-3 libpulse0`).

### As a Python package

Each release also contains a wheel and a source distribution:

```bash
pip install vocalis_analyzer-0.1.0-py3-none-any.whl
vocalis --help
vocalis-gui
```

---

## 4. Usage example

**First time?** The app opens a short guide on its first launch (later: **F1**). With
**Help → Open Demo Recording** you can try every step with a test recording before
using your own.

### Desktop app
1. **Import Audio** → choose an isolated vocal recording.
2. **Analyze** → wait for the progress bar.
3. Enter the song's **Tempo**. Play the song, pause on the first strong beat and click
   **Use Playhead** to set **Beat 1**. Choose the **Time signature**.
4. Check the notes: the black line is the measured pitch. A note whose bar does not sit on
   the line is probably wrong. Click it, press **P** to hear it, and drag it to the right pitch.
5. Click the first note, press **Ctrl+L** and type the lyrics, for example `さくらさくら`.
6. **Save** (Ctrl+S), then **Export** (Ctrl+E) → choose *VOCALOID4 file (\*.vsqx)*.
7. In VOCALOID4: *File → Open* the exported file.

### Command line: a complete, reproducible example
This example creates its own test recording, so you can run it without any audio file:

```bash
uv run python examples/make_demo_vocal.py demo.wav     # sings C3, E3, G3 (a test tone)
uv run vocalis analyze demo.wav --tempo 120 -o demo.vocalis
uv run vocalis export demo.vocalis demo.vsqx
uv run vocalis export demo.vocalis demo.mid
```

Expected output of the `analyze` step:

```text
Detected 3 notes (0 low-confidence).
Project saved to demo.vocalis
```

`demo.vsqx` opens in VOCALOID4 with three notes C3, E3 and G3. With your own recording,
replace `demo.wav` and set `--tempo` to the song's tempo.
`analyze` does not overwrite an existing project file (it may contain your edits); use
`-o` for another name or `--overwrite` to replace it.

### Keyboard shortcuts

| Key | Action | Key | Action |
|---|---|---|---|
| Ctrl+I | Import audio | Space | Play / pause |
| F5 | Analyze | P | Play the selected note |
| Ctrl+S | Save | Ctrl+Z / Ctrl+Y | Undo / redo |
| Ctrl+E | Export | Ins / Delete | Add / delete notes |
| Ctrl+L | Enter lyrics | Ctrl + mouse wheel | Zoom the piano roll |

### Things worth knowing
- **Note names follow VOCALOID:** MIDI note 60 is **C3**, as in VOCALOID's piano roll
  (many other programs call it C4).
- **Lyrics for VSQX must be Japanese kana** (hiragana or katakana). Each note gets the
  phonemes VOCALOID expects (さ → `s a`, きゃ → `k' a`). `ー` repeats the previous vowel;
  `っ` becomes a short rest. Other lyrics are exported and sung as "a", with a warning.
- Notes are only as good as the recording: use a clean, isolated vocal.

### VOCALOID4 compatibility
The VSQX export was built from a file saved by VOCALOID4 itself and **tested in VOCALOID4
Editor 4.0.0.3 with MIKU V4X Original**: the files open without warnings, and notes, lyrics,
phonemes, tempo and time signature are correct. Details: [docs/vocaloid4-test.md](docs/vocaloid4-test.md).

![Exported project opened in VOCALOID4](docs/screenshot-vocaloid4.png)

---

## 5. Development and testing

```bash
uv sync                                       # install, including development tools
uv run pytest                                 # run all tests (GUI tests run off-screen)
uv run pytest --cov=vocalis_analyzer --cov-branch --cov-report=term-missing
uv run ruff check .                           # static checks
uv run ruff format .                          # formatting
uv run pre-commit install                     # run Ruff automatically before each commit
uv build                                      # build the wheel and sdist into dist/
```

**Tests:** about 330 automated tests cover normal, boundary and error cases: audio loading,
pitch detection (with generated test tones), note extraction, editing and undo, lyrics,
project files, MIDI and VSQX export (checked against a real VOCALOID4 file), the command
line, the desktop window, autosave and recovery, and one end-to-end test of the whole
workflow. How each acceptance test of the project requirements is covered:
[docs/test-plan.md](docs/test-plan.md).

**Continuous integration** (GitHub Actions):
- [`ci.yml`](.github/workflows/ci.yml): on every push and pull request, Ruff and all tests on
  Python 3.12 and 3.13, then the wheel is built, installed into an empty environment and
  run as a smoke test.
- [`release.yml`](.github/workflows/release.yml): on a version tag (`v*`), tests on Windows,
  builds the Windows app with PyInstaller, builds the wheel and sdist, and publishes a
  GitHub Release.

### Project structure

```text
src/vocalis_analyzer/
├── core/          # no GUI code: audio, pitch analysis, notes, editing/undo, lyrics,
│                  # project files, MIDI/VSQX export, autosave
├── cli/           # command-line interface (vocalis analyze / export)
└── gui/           # PySide6 desktop application
tests/             # pytest tests; tests/data/jp_reference.vsqx is a real VOCALOID4 file
examples/          # demo recording generator for the usage example
packaging/         # start script for the Windows app (PyInstaller)
docs/              # test plan, VOCALOID4 test record, screenshots;
                   # translations in docs/zh-CN/ and docs/ja/
```

The `core` package never imports Qt, so all analysis and export logic is tested without a
display, and the command line and the desktop app share exactly the same code.

---

## Limitations

- **Isolated vocals only.** On a full song with instruments, the pitch detection also hears
  the instruments and the notes are unreliable. Vocal separation is not included.
- **One constant tempo** per project; the tempo is not detected automatically.
- **VSQX export:** one track; lyrics must be Japanese kana; dynamics, vibrato, pitch bends
  and other expression parameters are not exported; the singer is fixed to
  MIKU V4X Original (change it in VOCALOID after opening).
- **MIDI lyrics** are stored as UTF-8; some programs expect another encoding for Japanese.
- Notes are an **approximation** to correct by ear, not a perfect transcription.
- **Wide vibrato and repeated notes:** a vibrato wider than about 0.7 semitone can split
  one sung note into several or drop short pieces, and two syllables sung on the same
  pitch without a pause become one note. Fix these by hand: resize the note and add the
  missing one (double-click in the piano roll).
- Analysis cannot be cancelled once started (about 1 minute for a 3–4 minute recording on a
  laptop CPU).
- Only one autosave slot: running two copies of the app at once shares the recovery file.
- The export contains notes and lyrics, not a finished mix: the VOCALOID rendering sounds
  drier and plainer than a produced original until you add expression and effects.

### Planned after the course
Optional AI features (vocal separation, lyric recognition, better pitch tracking) as
separately installable extras, Chinese and English lyrics, vibrato and expression export.
The application will always keep working without them.

---

## License

Vocalis Analyzer is released under the [MIT License](LICENSE).

The Windows app bundles third-party open-source components under their own licenses,
including Qt / PySide6 (LGPL-3.0), FFmpeg as used by Qt Multimedia (LGPL-2.1+),
libsndfile (LGPL-2.1), librosa (ISC), NumPy and SciPy (BSD), numba (BSD), mido (MIT) and
platformdirs (MIT). The app is built as a folder ("onedir") so these libraries remain
separate, replaceable files.

*Development note: this is an individual course project for "Open Source Software
Development and Technology". AI coding assistants were used for design discussion, code 
review; all code was reviewed, tested and is maintained by the author.*