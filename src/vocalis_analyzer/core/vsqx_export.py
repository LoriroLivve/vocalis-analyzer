"""VSQX export for VOCALOID4: one vocal track with Japanese lyrics.

The structure copies a file saved by VOCALOID4 Editor 4.0.0.3
(tests/data/jp_reference.vsqx). Exported: notes, Japanese lyrics with
phonemes, tempo and time signature. Not exported: dynamics, vibrato,
pitch bends and other expression parameters.
"""

import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from vocalis_analyzer.core.export_common import ExportError, bar_ticks, notes_to_ticks
from vocalis_analyzer.core.model import TICKS_PER_QUARTER, Project
from vocalis_analyzer.core.phonemes import (
    DEFAULT_LYRIC,
    DEFAULT_PHONEMES,
    is_small_tsu,
    lyric_to_phonemes,
    vowel_of,
)

NS = "http://www.yamaha.co.jp/vocaloid/schema/vsq4/"
XSI = "http://www.w3.org/2001/XMLSchema-instance"
PRE_MEASURES = 4  # empty bars VOCALOID places before bar 1
VELOCITY = 64

# Style values copied from the reference file; vibrato is switched off.
PART_STYLE = (
    ("accent", 50),
    ("bendDep", 8),
    ("bendLen", 0),
    ("decay", 50),
    ("fallPort", 0),
    ("opening", 127),
    ("risePort", 0),
)
NOTE_STYLE = (
    ("accent", 50),
    ("bendDep", 0),
    ("bendLen", 0),
    ("decay", 50),
    ("fallPort", 0),
    ("opening", 127),
    ("risePort", 0),
    ("vibLen", 0),
    ("vibType", 0),
)
STYLE_PLUGIN = (
    "ACA9C502-A04B-42b5-B2EB-5CEA36D16FCE",
    "VOCALOID2 Compatible Style",
    "3.0.0.1",
)
AUX_CONTENT = "VlNDSwAAAAADAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="


@dataclass(frozen=True)
class Singer:
    id: str
    name: str
    bs: int = 0  # voice bank language: 0 = Japanese
    pc: int = 0


DEFAULT_SINGER = Singer("BCNFCY43LB2LZCD4", "MIKU_V4X_Original_EVEC")


@dataclass
class VsqxReport:
    notes_written: int = 0
    small_tsu_rests: int = 0
    unsupported_lyrics: list[str] = field(default_factory=list)

    def warnings(self) -> list[str]:
        messages = []
        if self.small_tsu_rests:
            messages.append(
                f"{self.small_tsu_rests} note(s) with っ were exported as short "
                "rests, because っ is a short silence in Japanese singing."
            )
        if self.unsupported_lyrics:
            examples = ", ".join(self.unsupported_lyrics[:5])
            messages.append(
                f"{len(self.unsupported_lyrics)} lyric(s) are not supported Japanese "
                f"kana and will be sung as 'a' (for example: {examples}). VSQX export "
                "currently supports Japanese lyrics only."
            )
        return messages


def _el(parent: ET.Element, tag: str, text=None, **attrib) -> ET.Element:
    element = ET.SubElement(parent, f"{{{NS}}}{tag}", attrib)
    if text is not None:
        element.text = str(text)
    return element


def _add_style(parent: ET.Element, tag: str, values) -> None:
    style = _el(parent, tag)
    for name, value in values:
        _el(style, "v", value, id=name)


def _add_mixer(root: ET.Element) -> None:
    mixer = _el(root, "mixer")
    master = _el(mixer, "masterUnit")
    for tag, value in (("oDev", 0), ("rLvl", 0), ("vol", 0)):
        _el(master, tag, value)
    vs_unit = _el(mixer, "vsUnit")
    _el(vs_unit, "tNo", 0)
    mono_unit = _el(mixer, "monoUnit")
    for unit in (vs_unit, mono_unit):
        for tag, value in (
            ("iGin", 0),
            ("sLvl", -898),
            ("sEnable", 0),
            ("m", 0),
            ("s", 0),
            ("pan", 64),
            ("vol", 0),
        ):
            _el(unit, tag, value)
    st_unit = _el(mixer, "stUnit")
    for tag, value in (("iGin", 0), ("m", 0), ("s", 0), ("vol", -129)):
        _el(st_unit, tag, value)


def build_vsqx(project: Project, singer: Singer = DEFAULT_SINGER):
    """Build the VSQX XML tree. Returns (root element, report)."""
    notes = notes_to_ticks(project)
    if not notes:
        raise ExportError(
            "There are no notes to export. Analyze the recording or add notes first."
        )
    report = VsqxReport()
    bar = bar_ticks(project.time_signature)

    root = ET.Element(f"{{{NS}}}vsq4", {f"{{{XSI}}}schemaLocation": f"{NS} vsq4.xsd"})
    _el(root, "vender", "Yamaha corporation")
    _el(root, "version", "4.0.0.3")

    voice = _el(_el(root, "vVoiceTable"), "vVoice")
    _el(voice, "bs", singer.bs)
    _el(voice, "pc", singer.pc)
    _el(voice, "id", singer.id)
    _el(voice, "name", singer.name)
    voice_params = _el(voice, "vPrm")
    for tag in ("bre", "bri", "cle", "gen", "ope"):
        _el(voice_params, tag, 0)

    _add_mixer(root)

    master = _el(root, "masterTrack")
    _el(master, "seqName", "Vocalis Analyzer")
    _el(master, "comment", "Exported by Vocalis Analyzer")
    _el(master, "resolution", TICKS_PER_QUARTER)
    _el(master, "preMeasure", PRE_MEASURES)
    time_sig = _el(master, "timeSig")
    _el(time_sig, "m", 0)
    _el(time_sig, "nu", project.time_signature.numerator)
    _el(time_sig, "de", project.time_signature.denominator)
    tempo = _el(master, "tempo")
    _el(tempo, "t", 0)
    _el(tempo, "v", round(project.tempo_bpm * 100))  # VSQX stores BPM x 100

    track = _el(root, "vsTrack")
    _el(track, "tNo", 0)
    _el(track, "name", "Track")
    _el(track, "comment", "Track")
    part = _el(track, "vsPart")
    _el(part, "t", PRE_MEASURES * bar)  # the part starts at bar 1
    play_time = _el(part, "playTime")  # filled in after the notes
    _el(part, "name", "NewPart")
    _el(part, "comment", "New Musical Part")
    plugin = _el(part, "sPlug")
    for tag, value in zip(("id", "name", "version"), STYLE_PLUGIN, strict=True):
        _el(plugin, tag, value)
    _add_style(part, "pStyle", PART_STYLE)
    singer_el = _el(part, "singer")
    _el(singer_el, "t", 0)
    _el(singer_el, "bs", singer.bs)
    _el(singer_el, "pc", singer.pc)

    previous_vowel = None
    last_end = 0
    for note in notes:
        lyric = note.lyric.strip()
        if is_small_tsu(lyric):
            report.small_tsu_rests += 1  # っ: a short silence, so no note
            previous_vowel = None
            continue
        if not lyric:
            lyric, phonemes = DEFAULT_LYRIC, DEFAULT_PHONEMES
        else:
            phonemes = lyric_to_phonemes(lyric, previous_vowel)
            if phonemes is None:
                report.unsupported_lyrics.append(lyric)
                phonemes = DEFAULT_PHONEMES
        element = _el(part, "note")
        _el(element, "t", note.start)  # relative to the part start
        _el(element, "dur", note.length)
        _el(element, "n", note.pitch)
        _el(element, "v", VELOCITY)
        _el(element, "y", lyric)
        _el(element, "p", phonemes)
        _add_style(element, "nStyle", NOTE_STYLE)
        previous_vowel = vowel_of(phonemes)
        last_end = note.start + note.length
        report.notes_written += 1
    _el(part, "plane", 0)
    play_time.text = str(max(1, math.ceil(last_end / bar)) * bar)

    _el(root, "monoTrack")
    _el(root, "stTrack")
    aux = _el(root, "aux")
    _el(aux, "id", "AUX_VST_HOST_CHUNK_INFO")
    _el(aux, "content", AUX_CONTENT)
    return root, report


def export_vsqx(
    project: Project, path: str | Path, singer: Singer = DEFAULT_SINGER
) -> VsqxReport:
    root, report = build_vsqx(project, singer)
    ET.register_namespace("", NS)
    ET.register_namespace("xsi", XSI)
    tree = ET.ElementTree(root)
    ET.indent(tree, space="\t")
    try:
        tree.write(path, encoding="UTF-8", xml_declaration=True)
    except OSError as exc:
        raise ExportError(
            f"Could not write {path}. Check that the folder exists and "
            "that the file is not open in another program."
        ) from exc
    return report
