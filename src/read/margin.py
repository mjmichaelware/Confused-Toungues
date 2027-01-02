"""What a verse is tied to: the strongest few, each with the words that prove it and how often luck makes one as strong."""

import json

from src.data.books import all_books, title
from src.link.chance import label, numbers

SHOWN = 3
_GREEK = {book.osis for book in all_books("greek")}


def luck(row):
    """How often luck makes a link as strong as this one, from the table for its kind: one Testament alone, or one reaching into the other."""
    across = (row["verse_a"].split(".")[0] in _GREEK) != (row["verse_b"].split(".")[0] in _GREEK)
    return label(numbers()["lines"][f"{row['plane']} {'across' if across else row['language']}"], row["bits"])


def ties(db, ref):
    """{links: [...], more: how many are not shown}. A pair joined both by rare words and by a phrase is told once, by the stronger."""
    found = {}
    for r in db.execute("SELECT * FROM link WHERE plane != 'passage' AND (verse_a = ?1 OR verse_b = ?1) ORDER BY bits DESC, verse_a, verse_b", (ref,)):
        other = r["verse_b"] if r["verse_a"] == ref else r["verse_a"]
        found.setdefault(other, r)
    strong = [{"verse": other, "title": title(other), "bits": r["bits"], "plane": r["plane"], "sort": r["sort"], "listed": r["listed"], "shared": [_word(db, w) for w in json.loads(r["shared"])],
               "odds": luck(r), "kjv": _english(db, other)} for other, r in list(found.items())[:SHOWN]]
    return {"links": strong, "more": [[other, title(other)] for other in list(found)[SHOWN:]]}


def _word(db, code):
    row = db.execute("SELECT form, sound, gloss FROM lemma WHERE language = ? AND number = ?", (code[0], int(code[1:]))).fetchone()
    return {"word": code, "form": row["form"], "sound": row["sound"], "gloss": row["gloss"].split(",")[0]}


def _english(db, ref):
    row = db.execute("SELECT text FROM verse JOIN version ON version.plane = 'kjv' AND version.verse = english_id WHERE id = ?", (ref,)).fetchone()
    return row["text"] if row else ""
