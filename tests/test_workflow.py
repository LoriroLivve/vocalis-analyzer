"""End-to-end test of the non-AI workflow (the specification's Test A), without GUI.

Import -> analyze -> edit (with undo/redo) -> lyrics -> tempo and time signature
-> save -> reopen -> export MIDI and VSQX, checking the result at each step.
"""

import xml.etree.ElementTree as ET

import mido
import numpy as np

from vocalis_analyzer.core.editing import NoteEditor
from vocalis_analyzer.core.lyrics import split_syllables
from vocalis_analyzer.core.model import Project, TimeSignature
from vocalis_analyzer.core.pipeline import export_project, run_analysis
from vocalis_analyzer.core.project_io import load_project, save_project
from vocalis_analyzer.core.vsqx_export import NS

N = {"v": NS}


def test_full_non_ai_workflow(make_sine, write_audio, tmp_path):
    # Import: A3, E3 and C3 with short pauses (VOCALOID naming: 60 = C3)
    pause = np.zeros(int(0.25 * 22050), np.float32)
    samples = np.concatenate(
        [make_sine(220, 0.5), pause, make_sine(330, 0.5), pause, make_sine(262, 0.5)]
    )
    audio_path = write_audio("vocal.wav", samples).resolve()
    project = Project(audio_path=str(audio_path))

    # Analyze: CPU pitch detection -> notes
    run_analysis(project)
    assert project.f0 is not None
    assert [n.pitch for n in project.notes] == [57, 64, 60]

    # Edit: change, undo, redo, add, delete
    editor = NoteEditor(project)
    editor.update_note(0, "Change pitch", pitch=55)
    editor.undo()
    assert project.notes[0].pitch == 57
    editor.redo()
    assert project.notes[0].pitch == 55
    editor.add_note_after(2)
    editor.delete_notes([3])
    assert len(project.notes) == 3

    # Lyrics and music settings
    editor.set_lyrics([0, 1, 2], split_syllables("さくら"))
    project.tempo_bpm = 101.0
    project.time_signature = TimeSignature(3, 4)

    # Save, close, reopen: everything is preserved
    project_file = tmp_path / "song.vocalis"
    save_project(project, project_file)
    reopened = load_project(project_file)
    assert reopened == project

    # Export MIDI and VSQX without warnings
    assert export_project(reopened, tmp_path / "song.mid") == []
    assert export_project(reopened, tmp_path / "song.vsqx") == []

    midi = mido.MidiFile(tmp_path / "song.mid", charset="utf-8")
    assert [m.note for m in midi.tracks[1] if m.type == "note_on"] == [55, 64, 60]
    assert [m.text for m in midi.tracks[1] if m.type == "lyrics"] == ["さ", "く", "ら"]

    root = ET.parse(tmp_path / "song.vsqx").getroot()
    notes = root.findall("v:vsTrack/v:vsPart/v:note", N)
    assert [
        (n.findtext("v:y", namespaces=N), n.findtext("v:p", namespaces=N))
        for n in notes
    ] == [("さ", "s a"), ("く", "k M"), ("ら", "4 a")]
    assert root.findtext("v:masterTrack/v:tempo/v:v", namespaces=N) == "10100"
