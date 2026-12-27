"""Splitting lyric text into syllables, and choosing which notes receive them."""

SMALL_KANA = frozenset("ぁぃぅぇぉゃゅょゎァィゥェォャュョヮ")
SKIPPED = frozenset('、。，．・！？!?,.;:「」『』（）()[]"…-')


def _is_kana(ch: str) -> bool:
    return "\u3040" <= ch <= "\u30ff"  # hiragana and katakana blocks


def _is_latin(ch: str) -> bool:
    return ch.isascii() and ch.isalnum()


def split_syllables(text: str) -> list[str]:
    """Split lyric text into one syllable per note.

    - Each kana is a syllable; small kana join the previous kana (きゃ, みゅ).
    - っ and ー are syllables of their own.
    - Each other non-Latin character (for example a Chinese character) is a syllable.
    - Latin text is split on spaces and hyphens: "sa-ku-ra" -> sa, ku, ra.
    - Spaces, line breaks and punctuation are ignored.
    """
    syllables: list[str] = []
    for token in text.split():
        latin = ""
        for ch in token:
            if _is_latin(ch) or (ch == "'" and latin):
                latin += ch
                continue
            if latin:
                syllables.append(latin)
                latin = ""
            if ch in SKIPPED:
                continue
            if ch in SMALL_KANA and syllables and _is_kana(syllables[-1][-1]):
                syllables[-1] += ch
            else:
                syllables.append(ch)
        if latin:
            syllables.append(latin)
    return syllables


def lyric_targets(selected_rows: list[int], note_count: int) -> list[int]:
    """Rows that receive lyrics, in order.

    Several selected notes: exactly those. One selected note: that note and
    all notes after it. Nothing selected: all notes from the first one.
    """
    if len(selected_rows) > 1:
        return sorted(selected_rows)
    start = selected_rows[0] if selected_rows else 0
    return list(range(start, note_count))
