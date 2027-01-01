"""Clementine Vulgate, in its own verse numbers.

Psalm 23 in English is Psalm 22 here. The Latin number is kept.
The English chapter is only a map, not a second copy of the text.
"""

import re

from src.data.books import by_macula
from src.data.fetch import gate

_MARK = re.compile(r'<(/?)(book|c|v|ve)\b([^>]*)>')
_ID = re.compile(r'\bid="([^"]+)"')


def english_psalm(chapter):
    """The King James psalm that this Clementine psalm opens."""
    if chapter <= 8 or chapter >= 148:
        return chapter
    if chapter == 9:
        return 9
    if 10 <= chapter <= 112:
        return chapter + 1
    if chapter == 113:
        return 114
    if chapter in (114, 115):
        return 116
    if 116 <= chapter <= 145:
        return chapter + 1
    return 147


def read(path, digest):
    raw = gate(path, digest).decode("utf-8")
    verses = {}
    book = chapter = verse = None
    buf = []
    pos = 0

    def flush():
        nonlocal buf
        if book and chapter and verse and buf:
            verses[f"{book}.{chapter}.{verse}"] = " ".join("".join(buf).split())
        buf = []

    for match in _MARK.finditer(raw):
        if verse and book:
            buf.append(raw[pos:match.start()])
        kind = match.group(2)
        ident = _ID.search(match.group(3) or "")
        if kind == "book" and match.group(1) != "/" and ident:
            flush()
            try:
                book = by_macula(ident.group(1)).osis
            except KeyError:
                book = None
            chapter = verse = None
        elif kind == "c" and match.group(1) != "/" and ident and book:
            flush()
            chapter = ident.group(1)
            verse = None
        elif kind == "v" and match.group(1) != "/" and ident and book:
            flush()
            verse = ident.group(1)
        elif kind == "ve":
            flush()
            verse = None
        pos = match.end()
    return verses
