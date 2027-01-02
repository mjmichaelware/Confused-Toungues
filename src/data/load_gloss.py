"""MACULA: a gloss, a sound and a Greek partner for every joined piece of the Hebrew text, set beside the right word."""

import collections
import csv
import functools
import itertools
import re

from src.data.books import from_macula
from src.data.clean import greek_letters, letters, mended_greek
from src.data.fetch import opened
from src.data.load_greek import ENDINGS, one_number, stems

JOINED = ("suffix", "particle", "preposition", "conjunction")
Row = collections.namedtuple("Row", "verse word text sound number greek greek_number gloss stem morph language pos key doers means")


def _table():
    with opened("WLC/tsv/macula-hebrew.tsv") as handle:
        for row in csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE):
            row["greek"] = mended_greek(row["greek"] or "")
            yield row


@functools.cache
def partners():
    """Bare Greek form -> its number, when at least 95 of 100 numbered places agree."""
    seen = collections.defaultdict(collections.Counter)
    for row in _table():
        number = re.match(r"\d*", row["greekstrong"] or "").group()
        if number and re.match(r"\d+", row["strongnumberx"] or ""):
            seen[greek_letters(row["greek"])][number] += 1
    return {form: c.most_common(1)[0][0] for form, c in seen.items() if c.most_common(1)[0][1] >= .95 * c.total()}


def greek_number(greek, given, pos):
    """The number of the Greek partner: the source's own, or its form's, or its stem's when only one word has that stem."""
    number, form = re.match(r"\d*", given or "").group(), greek_letters(greek)
    number = number or partners().get(form, "")
    if form and not number and pos in ("noun", "adjective"):
        for k in range(1, 4):
            found = stems().get(form[:-k]) if form[-k:] in ENDINGS else None
            if found and len(form) - k >= 4:
                number = min(found) if len(found) == 1 else ""
                break
    return one_number().get(number, number)


def rows():
    """Every row of the table in order. Joined pieces carry letters after old numbers, such as 1886a; those get 0,
    or Dothan (1886) would own every 'the'."""
    for row in _table():
        digits = re.match(r"\d+", row["strongnumberx"] or "")
        joined = digits and row["strongnumberx"][-1].isalpha() and row["pos"] in JOINED
        verse, word = from_macula(row["ref"])
        yield Row(verse, word, row["text"], row["transliteration"] or "", None if not digits else 0 if joined else int(digits.group()), row["greek"],
                  greek_number(row["greek"], row["greekstrong"], row["pos"]) if digits else "",
                  (row["gloss"] or "").replace(".", " ").replace("i(es)", "y").strip(), row["stem"] or "", row["morph"] or "", row["lang"] or "", row["pos"] or "",
                  _key(row["xml:id"]), _doers(row["frame"]), [_key(x) for x in (row["participantref"] or row["subjref"] or "").split()])


def _key(name):
    """'o010010030021' -> 10010030021. The letter after some numbers marks a built-in the."""
    return int(re.sub(r"\D", "", name) or 0)


def _doers(frame):
    """'A0:010010030022; A1:...' -> the rows that do what the verb says; often the source gives none.

    A0 is the doer, except where there is an AA. Then AA is the one who causes it, and A0 is the one it is done to: in Exodus 12:12 the LORD strikes (AA) the firstborn (A0).
    """
    found = re.search(r"AA:([\d;]+)", frame or "") or re.search(r"A0:([\d;]+)", frame or "")
    return [int(x) for x in found[1].split(";") if x] if found else []


def align(left, right):
    """Match two cuttings of one verse by letters. left: [(key, letters)], right: [letters]. Returns a key or None for each on the right.

    Each side is laid out letter by letter; a piece on the right belongs to the word its first letter falls in, as long as
    the letters around it agree. Position counts are not used: they drift after the first difference.
    """
    a = [(key, ch) for key, text in left for ch in text]
    b = [(index, ch) for index, text in enumerate(right) for ch in text]
    out, i, j = [None] * len(right), 0, 0
    agreed, size = collections.Counter(), collections.Counter(index for index, _ in b)
    first = {}
    while i < len(a) and j < len(b):
        if a[i][1] == b[j][1]:
            agreed[b[j][0]] += 1
            first.setdefault(b[j][0], a[i][0])
            i, j = i + 1, j + 1
            continue
        for skip in range(1, 40):  # the shortest slide that brings four letters back in step
            tries = [(x, skip - x) for x in range(skip + 1)]
            hit = next((t for t in tries if _same(a, b, i + t[0], j + t[1])), None)
            if hit:
                i, j = i + hit[0], j + hit[1]
                break
        else:
            break
    for index in range(len(right)):
        if size[index] and agreed[index] == size[index]:
            out[index] = first[index]
    return out


def _same(a, b, i, j, run=4):
    one, two = [ch for _, ch in a[i:i + run]], [ch for _, ch in b[j:j + run]]
    return bool(one) and one == two


def by_verse():
    for verse, group in itertools.groupby(rows(), key=lambda row: row.verse):
        yield verse, list(group)


def joined(verse_words, group):
    """[(Row, position of its word or None)] for one verse. Pieces with no letters of their own, such as the hidden 'the', follow the piece before."""
    places = align([(n, letters(w.text)) for n, w in enumerate(verse_words, 1)], [letters(row.text) for row in group])
    last = None
    for index, row in enumerate(group):
        if not letters(row.text):
            places[index] = last or next((p for p in places[index:] if p), None)
        last = places[index] or last
    return list(zip(group, places))
