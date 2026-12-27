import pytest

from vocalis_analyzer.core.phonemes import (
    JAPANESE_PHONEMES,
    is_small_tsu,
    lyric_to_phonemes,
    to_hiragana,
    vowel_of,
)

# Every phoneme symbol the table may use (VOCALOID4 Japanese set)
ALLOWED = {
    "a",
    "i",
    "M",
    "e",
    "o",
    "k",
    "k'",
    "g",
    "g'",
    "s",
    "S",
    "dz",
    "dZ",
    "t",
    "t'",
    "tS",
    "ts",
    "d",
    "d'",
    "n",
    "J",
    "h",
    "C",
    "p\\",
    "p\\'",
    "b",
    "b'",
    "p",
    "p'",
    "m",
    "m'",
    "4",
    "4'",
    "j",
    "w",
    "N\\",
}


@pytest.mark.parametrize(
    "lyric, phonemes",
    # the first five are copied from the VOCALOID4 reference file
    [
        ("さ", "s a"),
        ("く", "k M"),
        ("ら", "4 a"),
        ("きゃ", "k' a"),
        ("ん", "N\\"),
        ("あ", "a"),
        ("し", "S i"),
        ("ち", "tS i"),
        ("つ", "ts M"),
        ("ふ", "p\\ M"),
        ("に", "J i"),
        ("ひ", "C i"),
        ("り", "4' i"),
        ("しゃ", "S a"),
        ("ちょ", "tS o"),
        ("りゅ", "4' M"),
        ("を", "o"),
        ("ふぁ", "p\\ a"),
        ("てぃ", "t' i"),
    ],
)
def test_known_phonemes(lyric, phonemes):
    assert lyric_to_phonemes(lyric, None) == phonemes


def test_katakana_is_converted():
    assert to_hiragana("サクラ") == "さくら"
    assert lyric_to_phonemes("キャ", None) == "k' a"


def test_long_vowel_repeats_previous_vowel():
    assert lyric_to_phonemes("ー", "M") == "M"
    assert lyric_to_phonemes("ー", None) is None


@pytest.mark.parametrize(
    "lyric, phonemes",
    [
        ("ねぇ", "n e"),
        ("あぁ", "a"),
        ("もぉ", "m o"),
        ("うぅ", "M"),
        ("りぃ", "4' i"),
        ("きゃぁ", "k' a"),
        ("ねぇぇ", "n e"),
        ("ネェ", "n e"),
    ],
)
def test_small_vowel_lengthens_the_same_vowel(lyric, phonemes):
    assert lyric_to_phonemes(lyric, None) == phonemes


def test_small_vowel_with_another_vowel_is_not_guessed():
    assert lyric_to_phonemes("くぁ", None) is None  # a new sound, not a longer く
    assert lyric_to_phonemes("ふぁ", None) == "p\\ a"  # a known combination


def test_empty_lyric_has_no_phonemes():
    assert lyric_to_phonemes("", None) is None


def test_unsupported_lyrics():
    for lyric in ("la", "hello", "你", "さく", "っ"):
        assert lyric_to_phonemes(lyric, None) is None


def test_small_tsu():
    assert is_small_tsu("っ")
    assert is_small_tsu(" ッ ")
    assert not is_small_tsu("つ")


@pytest.mark.parametrize(
    "phonemes, vowel", [("s a", "a"), ("k M", "M"), ("N\\", None), ("", None)]
)
def test_vowel_of(phonemes, vowel):
    assert vowel_of(phonemes) == vowel


def test_table_is_complete_and_uses_only_known_symbols():
    assert len(JAPANESE_PHONEMES) > 110
    for kana, phonemes in JAPANESE_PHONEMES.items():
        assert set(phonemes.split()) <= ALLOWED, kana
