import pytest

from vocalis_analyzer.core.editing import NoteEditor
from vocalis_analyzer.core.lyrics import lyric_targets, split_syllables
from vocalis_analyzer.core.model import Note, Project


@pytest.mark.parametrize(
    "text, expected",
    [
        ("さくら", ["さ", "く", "ら"]),
        ("きゃりーぱみゅぱみゅ", ["きゃ", "り", "ー", "ぱ", "みゅ", "ぱ", "みゅ"]),
        ("がっこう", ["が", "っ", "こ", "う"]),
        ("さくら さくら", ["さ", "く", "ら", "さ", "く", "ら"]),
        ("サクラ、チャンス！", ["サ", "ク", "ラ", "チャ", "ン", "ス"]),
        ("ふぁいと", ["ふぁ", "い", "と"]),
        ("sa-ku-ra", ["sa", "ku", "ra"]),
        ("hello world", ["hello", "world"]),
        ("don't stop", ["don't", "stop"]),
        ("你好世界", ["你", "好", "世", "界"]),
        ("aきゃ", ["a", "きゃ"]),
        ("ゃ", ["ゃ"]),
        ("さ\nく\tら", ["さ", "く", "ら"]),
        ("", []),
        ("  、。 ", []),
    ],
)
def test_split_syllables(text, expected):
    assert split_syllables(text) == expected


@pytest.mark.parametrize(
    "selected, count, expected",
    [
        ([], 5, [0, 1, 2, 3, 4]),
        ([2], 5, [2, 3, 4]),
        ([3, 1], 5, [1, 3]),
        ([], 0, []),
    ],
)
def test_lyric_targets(selected, count, expected):
    assert lyric_targets(selected, count) == expected


@pytest.fixture
def editor():
    notes = [Note(i * 0.5, i * 0.5 + 0.5, 60 + i, confidence=0.4) for i in range(4)]
    return NoteEditor(Project(notes=notes))


def lyrics(editor):
    return [n.lyric for n in editor.notes]


def test_set_lyrics_is_one_undo_step(editor):
    assert editor.set_lyrics([0, 1, 2], ["さ", "く", "ら"]) == (3, 0)
    assert lyrics(editor) == ["さ", "く", "ら", ""]
    assert editor.undo_text() == "Enter lyrics"
    editor.undo()
    assert lyrics(editor) == ["", "", "", ""]
    assert not editor.can_undo()


def test_set_lyrics_reports_leftover_syllables(editor):
    assert editor.set_lyrics([2, 3], ["a", "b", "c"]) == (2, 1)
    assert lyrics(editor) == ["", "", "a", "b"]


def test_set_lyrics_keeps_confidence(editor):
    editor.set_lyrics([0], ["さ"])
    assert editor.notes[0].confidence == 0.4


def test_set_lyrics_with_nothing_to_assign(editor):
    assert editor.set_lyrics([], ["さ"]) == (0, 1)
    assert editor.set_lyrics([0], []) == (0, 0)
    assert not editor.can_undo()
