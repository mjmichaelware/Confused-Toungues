"""Three forms of a Hebrew word: full, without chant marks, letters only."""

import unicodedata

_CHANT = {chr(n) for n in range(0x0591, 0x05B0)}
_CHANT |= set("\u05BD\u05BF\u05C0\u05C3")


def full(text):
    return unicodedata.normalize("NFC", text)


def reading(text):
    """Vowels kept. Chant marks dropped. Combining marks put in one order."""
    bare = "".join(ch for ch in unicodedata.normalize("NFD", text) if ch not in _CHANT)
    return unicodedata.normalize("NFC", bare)


def letters(text):
    return "".join(ch for ch in text if "\u05D0" <= ch <= "\u05EA")


def same(a, b):
    """True when two files wrote one word, whatever the mark order."""
    return reading(a) == reading(b) and letters(a) == letters(b)
