"""Three forms of a Hebrew word: full, without chant marks, letters only."""

import re
import unicodedata

CHANT = re.compile("[\u0591-\u05AF\u05BD\u05BF\u05C0\u05C3\u034F\u200D/]")
NOT_LETTER = re.compile("[^\u05D0-\u05EA]")


def full(text):
    """Every mark kept, in one fixed order, with the cuts between joined pieces removed."""
    return unicodedata.normalize("NFC", text.replace("/", ""))


def reading(text):
    """Vowels kept, chant marks dropped."""
    return unicodedata.normalize("NFC", CHANT.sub("", text))


def letters(text):
    return NOT_LETTER.sub("", text)


def same(a, b):
    """True when two files wrote one word, whatever the order of its marks."""
    return reading(a) == reading(b)


def greek_letters(text):
    """Greek letters only: lower case, no accents, no breathings."""
    return "".join(ch for ch in unicodedata.normalize("NFD", text.lower()) if ch.isalpha())
