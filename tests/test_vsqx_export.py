import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from vocalis_analyzer.core.export_common import ExportError
from vocalis_analyzer.core.model import Note, Project, TimeSignature
from vocalis_analyzer.core.vsqx_export import NS, export_vsqx

REFERENCE = Path(__file__).parent / "data" / "jp_reference.vsqx"
N = {"v": NS}
NOTE_PATH = "v:vsTrack/v:vsPart/v:note"

# (t, dur, n, lyric, phonemes) exactly as saved by VOCALOID4 Editor
REFERENCE_NOTES = [
    (240, 1680, 72, "さ", "s a"),
    (1920, 960, 74, "く", "k M"),
    (2880, 960, 76, "ら", "4 a"),
    (3840, 960, 79, "きゃ", "k' a"),
    (4800, 480, 69, "ん", "N\\"),
]


def export(tmp_path, project):
    path = tmp_path / "out.vsqx"
    report = export_vsqx(project, path)
    return ET.parse(path).getroot(), report, path


def note_values(root):
    return [
        tuple(
            note.findtext(f"v:{tag}", namespaces=N)
            for tag in ("t", "dur", "n", "y", "p")
        )
        for note in root.findall(NOTE_PATH, N)
    ]


def tag_paths(element, prefix=""):
    """All element paths in a tree, like '/vsq4/masterTrack/tempo/v'."""
    path = f"{prefix}/{element.tag.split('}')[-1]}"
    paths = {path}
    for child in element:
        paths |= tag_paths(child, path)
    return paths


def reference_project():
    project = Project(tempo_bpm=101.0, time_signature=TimeSignature(3, 4))
    project.notes = [
        Note(project.ticks_to_seconds(t), project.ticks_to_seconds(t + dur), n, lyric=y)
        for t, dur, n, y, _ in REFERENCE_NOTES
    ]
    return project


def test_reproduces_vocaloid4_reference_notes(tmp_path):
    reference = ET.parse(REFERENCE).getroot()
    ours, report, _ = export(tmp_path, reference_project())
    assert note_values(ours) == note_values(reference)
    assert report.warnings() == []


@pytest.mark.parametrize(
    "path",
    [
        "v:masterTrack/v:resolution",
        "v:masterTrack/v:preMeasure",
        "v:masterTrack/v:timeSig/v:nu",
        "v:masterTrack/v:timeSig/v:de",
        "v:masterTrack/v:tempo/v:v",
        "v:vsTrack/v:vsPart/v:t",
        "v:vVoiceTable/v:vVoice/v:id",
        "v:vVoiceTable/v:vVoice/v:name",
        "v:vVoiceTable/v:vVoice/v:bs",
        "v:vsTrack/v:vsPart/v:singer/v:bs",
    ],
)
def test_matches_reference_values(tmp_path, path):
    reference = ET.parse(REFERENCE).getroot()
    ours, _, _ = export(tmp_path, reference_project())
    assert ours.findtext(path, namespaces=N) == reference.findtext(path, namespaces=N)


def test_same_structure_as_reference_except_vibrato(tmp_path):
    reference = ET.parse(REFERENCE).getroot()
    ours, _, _ = export(tmp_path, reference_project())
    expected = {p for p in tag_paths(reference) if "seq" not in p.split("/")}
    assert tag_paths(ours) == expected


def test_file_is_utf8_xml(tmp_path):
    _, _, path = export(tmp_path, reference_project())
    data = path.read_bytes()
    assert data.startswith(b"<?xml")
    assert "きゃ".encode() in data


def test_part_starts_after_four_bars_of_4_4(tmp_path):
    root, _, _ = export(tmp_path, Project(notes=[Note(0.0, 0.5, 60)]))
    assert root.findtext("v:vsTrack/v:vsPart/v:t", namespaces=N) == "7680"


def test_small_tsu_becomes_a_rest(tmp_path):
    project = Project(
        notes=[
            Note(0.0, 0.5, 60, lyric="さ"),
            Note(0.5, 0.6, 60, lyric="っ"),
            Note(0.6, 1.0, 62, lyric="た"),
        ]
    )
    root, report, _ = export(tmp_path, project)
    assert [v[4] for v in note_values(root)] == ["s a", "t a"]
    assert report.small_tsu_rests == 1
    assert "っ" in report.warnings()[0]


def test_long_vowel_uses_previous_vowel(tmp_path):
    project = Project(
        notes=[Note(0.0, 0.5, 60, lyric="く"), Note(0.5, 1.0, 60, lyric="ー")]
    )
    root, _, _ = export(tmp_path, project)
    assert [v[4] for v in note_values(root)] == ["k M", "M"]


def test_lengthened_vowel_is_exported_without_a_warning(tmp_path):
    project = Project(notes=[Note(0.0, 0.5, 60, lyric="ねぇ")])
    root, report, _ = export(tmp_path, project)
    assert [(v[3], v[4]) for v in note_values(root)] == [("ねぇ", "n e")]
    assert report.warnings() == []


def test_unsupported_kana_is_described_correctly(tmp_path):
    project = Project(notes=[Note(0.0, 0.5, 60, lyric="くぁ")])
    _, report, _ = export(tmp_path, project)
    assert "not supported Japanese kana" in report.warnings()[0]


def test_empty_and_unsupported_lyrics(tmp_path):
    project = Project(notes=[Note(0.0, 0.5, 60), Note(0.5, 1.0, 62, lyric="la")])
    root, report, _ = export(tmp_path, project)
    assert [(v[3], v[4]) for v in note_values(root)] == [("あ", "a"), ("la", "a")]
    assert report.unsupported_lyrics == ["la"]
    assert "la" in report.warnings()[0]


def test_empty_project_rejected(tmp_path):
    with pytest.raises(ExportError, match="no notes"):
        export_vsqx(Project(), tmp_path / "out.vsqx")


def test_unwritable_path(tmp_path):
    with pytest.raises(ExportError, match="Could not write"):
        export_vsqx(
            Project(notes=[Note(0.0, 0.5, 60)]), tmp_path / "missing" / "x.vsqx"
        )
