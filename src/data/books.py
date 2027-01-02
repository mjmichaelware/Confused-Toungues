"""Sixty-six books. OSIS, MACULA and English each map onto the others."""

class Book:
    def __init__(self, order, testament, osis, macula, english):
        self.order = order
        self.testament = testament
        self.osis = osis
        self.macula = macula
        self.english = english


_ROWS = """
1 hebrew Gen GEN Genesis
2 hebrew Exod EXO Exodus
3 hebrew Lev LEV Leviticus
4 hebrew Num NUM Numbers
5 hebrew Deut DEU Deuteronomy
6 hebrew Josh JOS Joshua
7 hebrew Judg JDG Judges
8 hebrew Ruth RUT Ruth
9 hebrew 1Sam 1SA 1 Samuel
10 hebrew 2Sam 2SA 2 Samuel
11 hebrew 1Kgs 1KI 1 Kings
12 hebrew 2Kgs 2KI 2 Kings
13 hebrew 1Chr 1CH 1 Chronicles
14 hebrew 2Chr 2CH 2 Chronicles
15 hebrew Ezra EZR Ezra
16 hebrew Neh NEH Nehemiah
17 hebrew Esth EST Esther
18 hebrew Job JOB Job
19 hebrew Ps PSA Psalms
20 hebrew Prov PRO Proverbs
21 hebrew Eccl ECC Ecclesiastes
22 hebrew Song SNG Song of Solomon
23 hebrew Isa ISA Isaiah
24 hebrew Jer JER Jeremiah
25 hebrew Lam LAM Lamentations
26 hebrew Ezek EZK Ezekiel
27 hebrew Dan DAN Daniel
28 hebrew Hos HOS Hosea
29 hebrew Joel JOL Joel
30 hebrew Amos AMO Amos
31 hebrew Obad OBA Obadiah
32 hebrew Jonah JON Jonah
33 hebrew Mic MIC Micah
34 hebrew Nah NAM Nahum
35 hebrew Hab HAB Habakkuk
36 hebrew Zeph ZEP Zephaniah
37 hebrew Hag HAG Haggai
38 hebrew Zech ZEC Zechariah
39 hebrew Mal MAL Malachi
40 greek Matt MAT Matthew
41 greek Mark MRK Mark
42 greek Luke LUK Luke
43 greek John JHN John
44 greek Acts ACT Acts
45 greek Rom ROM Romans
46 greek 1Cor 1CO 1 Corinthians
47 greek 2Cor 2CO 2 Corinthians
48 greek Gal GAL Galatians
49 greek Eph EPH Ephesians
50 greek Phil PHP Philippians
51 greek Col COL Colossians
52 greek 1Thess 1TH 1 Thessalonians
53 greek 2Thess 2TH 2 Thessalonians
54 greek 1Tim 1TI 1 Timothy
55 greek 2Tim 2TI 2 Timothy
56 greek Titus TIT Titus
57 greek Phlm PHM Philemon
58 greek Heb HEB Hebrews
59 greek Jas JAS James
60 greek 1Pet 1PE 1 Peter
61 greek 2Pet 2PE 2 Peter
62 greek 1John 1JN 1 John
63 greek 2John 2JN 2 John
64 greek 3John 3JN 3 John
65 greek Jude JUD Jude
66 greek Rev REV Revelation
""".strip().splitlines()

BOOKS = []
for line in _ROWS:
    order, testament, osis, macula, *english = line.split()
    BOOKS.append(Book(int(order), testament, osis, macula, " ".join(english)))

_BY_OSIS = {b.osis: b for b in BOOKS}
_BY_MACULA = {b.macula: b for b in BOOKS}
_BY_ENGLISH = {b.english.lower(): b for b in BOOKS}
_BY_ENGLISH["song of songs"] = _BY_OSIS["Song"]
_BY_ENGLISH["canticles"] = _BY_OSIS["Song"]
_BY_ENGLISH["psalm"] = _BY_OSIS["Ps"]


def all_books(testament=None):
    return [b for b in BOOKS if testament in (None, b.testament)]


def title(ref):
    """'Exod.26.20' -> 'Exodus 26:20'. A chapter or a book alone is named the same way."""
    book, *rest = ref.split(".")
    return " ".join([by_osis(book).english, ":".join(rest)]).strip()


def from_macula(ref):
    """'GEN 1:1!3' -> ('Gen.1.1', 3)"""
    place, _, word = ref.partition("!")
    book, numbers = place.split(" ")
    return f"{_BY_MACULA[book].osis}.{numbers.replace(':', '.')}", int(word or 0)


def by_osis(name):
    return _BY_OSIS[name]


def by_macula(name):
    return _BY_MACULA[name]


def by_english(name):
    return _BY_ENGLISH[name.strip().lower()]
