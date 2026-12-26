"""MIDI export: notes, lyrics (lyric meta-events), tempo and time signature."""

from pathlib import Path

import mido

from vocalis_analyzer.core.export_common import ExportError, notes_to_ticks
from vocalis_analyzer.core.model import TICKS_PER_QUARTER, Project

VELOCITY = 100
LYRIC_CHARSET = "utf-8"

# Order of events that share a tick: note_off, then lyric, then note_on.
_NOTE_OFF, _LYRIC, _NOTE_ON = 0, 1, 2


def export_midi(project: Project, path: str | Path) -> None:
    """Write a type-1 MIDI file: track 0 = tempo/time signature, track 1 = vocal."""
    notes = notes_to_ticks(project)
    if not notes:
        raise ExportError(
            "There are no notes to export. Analyze the recording or add notes first."
        )

    midi = mido.MidiFile(
        type=1, ticks_per_beat=TICKS_PER_QUARTER, charset=LYRIC_CHARSET
    )

    conductor = mido.MidiTrack()
    conductor.append(mido.MetaMessage("track_name", name="Conductor", time=0))
    conductor.append(
        mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(project.tempo_bpm), time=0)
    )
    conductor.append(
        mido.MetaMessage(
            "time_signature",
            numerator=project.time_signature.numerator,
            denominator=project.time_signature.denominator,
            time=0,
        )
    )
    midi.tracks.append(conductor)

    events = []  # (absolute tick, order, message)
    for note in notes:
        if note.lyric:
            events.append(
                (note.start, _LYRIC, mido.MetaMessage("lyrics", text=note.lyric))
            )
        events.append(
            (
                note.start,
                _NOTE_ON,
                mido.Message("note_on", note=note.pitch, velocity=VELOCITY),
            )
        )
        events.append(
            (
                note.start + note.length,
                _NOTE_OFF,
                mido.Message("note_off", note=note.pitch, velocity=0),
            )
        )
    events.sort(key=lambda event: (event[0], event[1]))

    vocal = mido.MidiTrack()
    vocal.append(mido.MetaMessage("track_name", name="Vocal", time=0))
    now = 0
    for tick, _, message in events:
        vocal.append(message.copy(time=tick - now))  # MIDI stores delta times
        now = tick
    midi.tracks.append(vocal)

    try:
        midi.save(path)
    except OSError as exc:
        raise ExportError(
            f"Could not write {path}. Check that the folder exists and "
            "that the file is not open in another program."
        ) from exc
