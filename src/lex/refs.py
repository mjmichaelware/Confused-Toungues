"""Read a Bible reference however a person writes it: Gen 1:1, Genesis 1.1, 1 Cor 13, First Samuel 3 v 4, Jude 5, Ps 23:1-3."""

import re

from src.data.books import all_books, by_osis

ONE_CHAPTER = {"Obad", "Phlm", "2John", "3John", "Jude"}
SHORT = {
    "Gen": "ge gn", "Exod": "ex exo", "Lev": "le lv", "Num": "nu nm nb", "Deut": "de dt", "Josh": "jos jsh", "Judg": "jdg jg jdgs", "Ruth": "rth ru",
    "1Sam": "1sa 1sm 1s", "2Sam": "2sa 2sm 2s", "1Kgs": "1ki 1kin 1k 1kings", "2Kgs": "2ki 2kin 2k 2kings", "1Chr": "1ch 1chron", "2Chr": "2ch 2chron",
    "Ezra": "ezr", "Neh": "ne", "Esth": "est es", "Job": "jb", "Ps": "psa psm pss psalm psalms", "Prov": "pro prv pr", "Eccl": "ecc ec eccles qoh qoheleth",
    "Song": "sos so songofsongs songofsol canticles cant sng ss", "Isa": "is", "Jer": "je jr", "Lam": "la", "Ezek": "eze ezk", "Dan": "da dn", "Hos": "ho",
    "Joel": "jl joe", "Amos": "am amo", "Obad": "ob oba", "Jonah": "jon jnh", "Mic": "mi", "Nah": "na nam", "Hab": "hb", "Zeph": "zep zp", "Hag": "hg",
    "Zech": "zec zc", "Mal": "ml", "Matt": "mt mat", "Mark": "mk mrk mr", "Luke": "lk luk lu", "John": "jn jhn joh", "Acts": "ac act", "Rom": "ro rm",
    "1Cor": "1co", "2Cor": "2co", "Gal": "ga", "Eph": "ep ephes", "Phil": "php pp philip", "Col": "co", "1Thess": "1th 1thes", "2Thess": "2th 2thes",
    "1Tim": "1ti 1tm", "2Tim": "2ti 2tm", "Titus": "tit ti", "Phlm": "phm philem pm", "Heb": "he hebr", "Jas": "jam jm", "1Pet": "1pe 1pt 1p",
    "2Pet": "2pe 2pt 2p", "1John": "1jn 1jhn 1jo 1joh 1j", "2John": "2jn 2jhn 2jo 2joh 2j", "3John": "3jn 3jhn 3jo 3joh 3j", "Jude": "jud jd",
    "Rev": "re rv revelations apocalypse apoc therevelation"}
ORDER = {"first": "1", "1st": "1", "i": "1", "second": "2", "2nd": "2", "ii": "2", "third": "3", "3rd": "3", "iii": "3"}


def _names():
    out = {}
    for book in all_books():
        for name in (book.osis, book.macula, book.english, *SHORT.get(book.osis, "").split()):
            out[name.lower().replace(" ", "")] = book.osis
    return out


NAMES = _names()
PLACE = re.compile(r"^(?P<book>(?:(?:[123]|1st|2nd|3rd|first|second|third|i{1,3})\s*)?[a-z][a-z. ]*?)\.?\s*"
                   r"(?:(?<=\s)(?:chapter|chap|ch)\.?\s*)?(?P<chapter>\d{1,3})?"
                   r"(?:(?:\s*[:.,]\s*|\s*(?:verses|verse|vv|vs|v)\.?\s*|\s+)(?P<verse>\d{1,3})[ab]?)?"
                   r"(?:\s*(?:-|–|—|to|through|and|&)\s*(?:(?P<chapter2>\d{1,3})\s*[:.]\s*)?(?P<end>\d{1,3})[ab]?)?$")


def book_of(name):
    """'1 Sam.' -> '1Sam', or None."""
    words = name.lower().replace(".", " ").split()
    if not words:
        return None
    if words[0] in ORDER and len(words) > 1:
        words[0] = ORDER[words[0]]
    key = "".join(words)
    if key in NAMES:
        return NAMES[key]
    near = {osis for name, osis in NAMES.items() if len(key) >= 3 and name.startswith(key) and not name.startswith("the")}
    return near.pop() if len(near) == 1 else None


def parse(text):
    """{book, chapter, verse, end_chapter, end} with None for what was not said, or None when it is not a reference."""
    found = PLACE.match(" ".join(text.lower().split()).strip(" ,;()[]\"'“”.!?"))
    book = found and book_of(found["book"])
    if not book:
        return None
    chapter, verse, end, end_chapter = (int(found[k]) if found[k] else None for k in ("chapter", "verse", "end", "chapter2"))
    if book in ONE_CHAPTER and chapter and verse is None and (chapter != 1 or end):
        chapter, verse = 1, chapter
    if end and verse is None:  # Genesis 1-3 is chapters
        end_chapter, end = end, None
    if chapter is None and verse is None and end:
        return None
    return {"book": book, "chapter": chapter, "verse": verse, "end_chapter": end_chapter, "end": end}


INSIDE = re.compile(r"(?:\b(?:[123]|1st|2nd|3rd|first|second|third|i{1,3})\s*)?\b[A-Za-z]{2,}(?: of [A-Za-z]+)?\.?\s*(?:chapter\s*)?\d{1,3}"
                    r"(?:\s*[:.]\s*\d{1,3}|\s+verses?\s+\d{1,3})?(?:\s*[-–]\s*\d{1,3}(?:[:.]\d{1,3})?)?(?!\d)", re.I)
ALSO_WORDS = set("is am he so as ho la do go no joe pro act mat ex re job ti song".split()) - {"job", "song"}  # short names that are words too; in a sentence they are places only with a verse behind them


def find_all(text):
    """Every reference inside a longer sentence: [(as parse gives it, start, end)]."""
    out, at = [], 0
    while match := INSIDE.search(text, at):
        place = parse(match.group())
        if place and place["verse"] is None and match.group().split()[0].lower().strip(".") in ALSO_WORDS:
            place = None
        if place:
            out.append((place, match.start(), match.end()))
        at = match.end() if place else match.start() + len(match.group().split()[0])
    return out


def verses(db, place, english=True):
    """The verse ids a parsed reference covers, in order. People quote English numbers, so those are tried first."""
    if not place:
        return []
    chapter, last = place["chapter"] or 1, place["end_chapter"] or place["chapter"] or 1
    low, high = place["verse"] or 1, place["end"] or (place["verse"] if last == chapter else None) or 999
    column = "english_id" if english else "id"
    rows = db.execute(f"SELECT id, {column} AS at FROM verse WHERE substr({column}, 1, ?) = ? ORDER BY place", (len(place["book"]) + 1, place["book"] + "."))
    out = []
    for row in rows:
        at = tuple(map(int, row["at"].split(".")[1:]))
        if (chapter, low) <= at <= (last, high):
            out.append(row["id"])
    return out


def shown(place):
    """A parsed reference in plain writing: '1 Samuel 3:4'."""
    line = by_osis(place["book"]).english
    if place["chapter"]:
        line += f" {place['chapter']}" + (f":{place['verse']}" if place["verse"] else "")
    if place["end"] or place["end_chapter"]:
        line += "-" + ":".join(str(x) for x in (place["end_chapter"], place["end"]) if x)
    return line
