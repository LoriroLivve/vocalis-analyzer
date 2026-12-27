"""Japanese kana -> VOCALOID4 Japanese phonemes.

VOCALOID writes Japanese phonemes in an X-SAMPA-like notation:
vowels a i M e o (M is the Japanese 'u'), consonants such as k, s, S (sh),
tS (ch), ts, 4 (the Japanese r), J (ny), C (hy), p\\ (f), and palatal
consonants with an apostrophe: k' as in kya.

Verified against a file saved by VOCALOID4 Editor:
さ=s a, く=k M, ら=4 a, きゃ=k' a, ん=N\\ (tests/data/jp_reference.vsqx).
"""

VOWELS = ("a", "i", "M", "e", "o")  # for the a, i, u, e, o columns

# Each kana row and the consonant used in each column (a, i, u, e, o).
_ROWS = {
    "あいうえお": ("", "", "", "", ""),
    "かきくけこ": ("k", "k'", "k", "k", "k"),
    "がぎぐげご": ("g", "g'", "g", "g", "g"),
    "さしすせそ": ("s", "S", "s", "s", "s"),
    "ざじずぜぞ": ("dz", "dZ", "dz", "dz", "dz"),
    "たちつてと": ("t", "tS", "ts", "t", "t"),
    "だぢづでど": ("d", "dZ", "dz", "d", "d"),
    "なにぬねの": ("n", "J", "n", "n", "n"),
    "はひふへほ": ("h", "C", "p\\", "h", "h"),
    "ばびぶべぼ": ("b", "b'", "b", "b", "b"),
    "ぱぴぷぺぽ": ("p", "p'", "p", "p", "p"),
    "まみむめも": ("m", "m'", "m", "m", "m"),
    "らりるれろ": ("4", "4'", "4", "4", "4"),
}

_SPECIAL = {
    "や": "j a",
    "ゆ": "j M",
    "よ": "j o",
    "わ": "w a",
    "を": "o",
    "ん": "N\\",
    # sounds borrowed from other languages
    "ふぁ": "p\\ a",
    "ふぃ": "p\\' i",
    "ふぇ": "p\\ e",
    "ふぉ": "p\\ o",
    "てぃ": "t' i",
    "でぃ": "d' i",
    "とぅ": "t M",
    "どぅ": "d M",
    "つぁ": "ts a",
    "つぃ": "ts i",
    "つぇ": "ts e",
    "つぉ": "ts o",
    "すぃ": "s i",
    "ずぃ": "dz i",
    "うぃ": "w i",
    "うぇ": "w e",
    "うぉ": "w o",
    "いぇ": "j e",
    "しぇ": "S e",
    "じぇ": "dZ e",
    "ちぇ": "tS e",
}

# Contracted sounds: i-column kana + small ゃ/ゅ/ょ use the i-column consonant.
_YOUON_BASES = "きぎしじちにひびぴみり"
_YOUON_ENDINGS = {"ゃ": "a", "ゅ": "M", "ょ": "o"}


def _build_table() -> dict[str, str]:
    table = {}
    for kana_row, consonants in _ROWS.items():
        for kana, consonant, vowel in zip(kana_row, consonants, VOWELS, strict=True):
            table[kana] = f"{consonant} {vowel}".strip()
    for base in _YOUON_BASES:
        consonant = table[base].split()[0]  # e.g. き -> k'
        for small, vowel in _YOUON_ENDINGS.items():
            table[base + small] = f"{consonant} {vowel}"
    table.update(_SPECIAL)
    return table


JAPANESE_PHONEMES = _build_table()
SMALL_VOWELS = "ぁぃぅぇぉ"  # same order as VOWELS
DEFAULT_LYRIC = "あ"
DEFAULT_PHONEMES = "a"


def to_hiragana(text: str) -> str:
    """Convert katakana to hiragana (ー and other characters are unchanged)."""
    return "".join(
        chr(ord(ch) - 0x60) if "\u30a1" <= ch <= "\u30f6" else ch for ch in text
    )


def is_small_tsu(lyric: str) -> bool:
    return to_hiragana(lyric.strip()) == "っ"


def lyric_to_phonemes(lyric: str, previous_vowel: str | None) -> str | None:
    """Phonemes for one note's lyric, or None if it is not supported.

    ー (long vowel mark) repeats the previous note's vowel. A small vowel that
    repeats the vowel before it (ねぇ, あぁ) only makes that sound longer.
    """
    kana = to_hiragana(lyric.strip())
    if kana == "ー":
        return previous_vowel
    if len(kana) > 1 and kana not in JAPANESE_PHONEMES and kana[-1] in SMALL_VOWELS:
        base = lyric_to_phonemes(kana[:-1], None)
        if base and vowel_of(base) == VOWELS[SMALL_VOWELS.index(kana[-1])]:
            return base
    return JAPANESE_PHONEMES.get(kana)


def vowel_of(phonemes: str) -> str | None:
    """The vowel a note ends on (used by a following ー), if any."""
    last = phonemes.split()[-1] if phonemes.strip() else ""
    return last if last in VOWELS else None
