"""MACULA gloss rows, then a join onto the Hebrew pieces.

Quotes inside a gloss are not special. The join uses letters, not the
piece number, because the two files split a word in different places
and every later number then drifts.
"""

import csv
from pathlib import Path

from src.data.books import by_macula
from src.data.clean import letters
from src.data.load_hebrew import split_word


def rows(data):
    path = Path(data) / "src" / "mh.tsv"
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE)
        return list(reader)


def _verse(ref):
    base = ref.split("!")[0]
    macula, cv = base.split(" ")
    chapter, verse = cv.split(":")
    return f"{by_macula(macula).osis}.{chapter}.{verse}"


def hebrew_letters(verse_rows):
    found = {}
    for ref, words in verse_rows:
        seq = []
        for word in words:
            parts, _ = split_word(word)
            texts = [letters(part["text"]) for part in parts] if parts else [letters(word["text"])]
            seq.extend(text for text in texts if text)
        found[ref] = seq
    return found


def gloss_letters(table):
    found = {}
    for row in table:
        bare = letters(row["text"])
        if bare:
            found.setdefault(_verse(row["ref"]), []).append(bare)
    return found


def _take(left, right):
    """How many pieces on each side make the same letters, or nothing."""
    if left and right and left[0] == right[0]:
        return 1, 1
    for span in (2, 3):
        if len(right) >= span and left and left[0] == "".join(right[:span]):
            return 1, span
        if len(left) >= span and right and right[0] == "".join(left[:span]):
            return span, 1
    return 0, 0


def align(hebrew, gloss):
    """Matched piece counts. A piece counts only when the letters agree."""
    i = j = 0
    got_h = got_g = 0
    while i < len(hebrew) and j < len(gloss):
        take_h, take_g = _take(hebrew[i:], gloss[j:])
        if take_h:
            got_h += take_h
            got_g += take_g
            i += take_h
            j += take_g
            continue
        if i + 1 < len(hebrew) and hebrew[i + 1] == gloss[j]:
            i += 1
        elif j + 1 < len(gloss) and gloss[j + 1] == hebrew[i]:
            j += 1
        else:
            i += 1
            j += 1
    return got_h, got_g


def join(verse_rows, table):
    """Over 99 percent should match. Verses that do not are listed, not forced."""
    hebrew = hebrew_letters(verse_rows)
    gloss = gloss_letters(table)
    matched = pieces = 0
    rest = []
    for ref, seq in hebrew.items():
        other = gloss.get(ref, [])
        got_h, got_g = align(seq, other)
        matched += got_g
        pieces += len(other)
        if got_h != len(seq) or got_g != len(other):
            rest.append(ref)
    return {"matched": matched, "pieces": pieces, "verses": rest}
