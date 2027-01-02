"""The telling words of a translation, verse by verse, so that the same map can be drawn in Latin and in English."""

import collections
import contextlib
import re
import sqlite3

from src.data.clean import fold
from src.link.sets import Verses

LETTERS = 6  # there is no Latin dictionary here, so a Latin word is known by its first letters
SHORTEST = 3
PSALMS = {9: (9, 0), 10: (9, 21), 114: (113, 0), 115: (113, 8), 116: (114, 0), 147: (146, 0)}  # Hebrew psalm -> Latin psalm, verses to add


def latin_id(verse, english, like_hebrew=()):
    """The Vulgate's own number. Outside the Psalms it goes with the English one, but for the chapters that are cut as in Hebrew; in the Psalms it counts
    verses like the Hebrew and psalms one behind."""
    book, chapter, number = verse.split(".")
    if book != "Ps":
        return verse if f"{book}.{chapter}" in like_hebrew else english
    chapter, number = int(chapter), int(number)
    if chapter == 116 and number > 9:
        return f"Ps.115.{number - 9}"
    if chapter == 147 and number > 11:
        return f"Ps.147.{number - 11}"
    there, more = PSALMS.get(chapter, (chapter if chapter < 9 or chapter > 147 else chapter - 1, 0))
    return f"Ps.{there}.{number + more}"


def _cut_alike(rows, texts):
    """Chapters with as many verses in Latin as in Hebrew."""
    def sizes(verses):
        return collections.Counter(v.rsplit(".", 1)[0] for v in verses)
    ours, theirs = sizes(r["id"] for r in rows), sizes(texts)
    return {chapter for chapter, n in ours.items() if theirs[chapter] == n}


def _names(texts):
    """Words nearly always written with a capital where no sentence starts."""
    high, low = collections.Counter(), collections.Counter()
    for text in texts:
        for before, word in re.findall(r"(^|[.?!:“\"]\s*|[^\w])([^\W\d_]+)", text):
            if not before.strip(" ,;[("):
                (high if word[0].isupper() and before else low)[word.lower()] += before != ""
    return {w for w in high if high[w] > 3 * low[w]}


def _stems(words):
    """English word -> its stem, by the same rules as the search"""
    with contextlib.closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE VIRTUAL TABLE t USING fts5 (word, tokenize = 'porter ascii')")
        db.executemany("INSERT INTO t VALUES (?)", ((w,) for w in words))
        db.execute("CREATE VIRTUAL TABLE v USING fts5vocab (t, instance)")
        return dict(db.execute("SELECT t.word, v.term FROM v JOIN t ON t.rowid = v.doc").fetchall())


def side(db, plane):
    """(every verse of the Bible in one translation, {verse: {telling word: the word as it is printed there}}). plane is kjv or latin."""
    texts = dict(db.execute("SELECT verse, text FROM version WHERE plane = ?", (plane,)).fetchall())
    rows = db.execute("SELECT id, english_id FROM verse ORDER BY place").fetchall()
    names, plain = _names(texts.values()), {}
    alike = _cut_alike(rows, texts) if plane == "latin" else ()
    for r in rows:
        text = texts.get(latin_id(*r, alike) if plane == "latin" else r["english_id"], "")
        words = [w for w in re.findall(r"[^\W\d_]+", text) if w.lower() not in names]
        plain[r["id"]] = {re.sub("que$", "", w.lower())[:LETTERS]: w.lower() for w in words if len(w) >= SHORTEST} if plane == "latin" else fold(" ".join(words)).split()
    if plane != "latin":
        stems = _stems({w for words in plain.values() for w in words})
        plain = {verse: {stems[w]: w for w in words if w in stems} for verse, words in plain.items()}
    return Verses([r["id"] for r in rows], [frozenset(plain[r["id"]]) for r in rows]), plain
