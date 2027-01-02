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


_SWAP = str.maketrans("χξΧΞ", "ξχΞΧ")


def mended_greek(text):
    """MACULA's old Greek column has every chi and xi the wrong way round: psyxe for psyche, echelthen for exelthen.
    Pieces in {braces} are its own fragments, not words."""
    return re.sub(r'"?\{[^}]*\}"?', "", text).translate(_SWAP).strip()


OLD = {"thou": "you", "thee": "you", "ye": "you", "thy": "your", "thine": "your", "unto": "to", "hath": "has", "doth": "does", "art": "are", "shalt": "shall",
       "wilt": "will", "hast": "have", "saith": "says", "spake": "spoke", "wast": "were", "thyself": "yourself", "ghost": "spirit"}


def fold(text):
    """English as it is searched: lower case, no marks, thou and its friends turned into you."""
    words = re.findall(r"[a-z0-9]+", text.lower().replace("’", "'").replace("'s", ""))
    return " ".join(OLD.get(w) or (w[:-3] if len(w) > 5 and w.endswith("eth") else w) for w in words)
