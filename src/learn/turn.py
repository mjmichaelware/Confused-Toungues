"""One turn: two forms, one question, your own words, then the mark. Nothing here reads your words to judge them."""

from src.claim.history import now
from src.claim.packet import verse
from src.data.store import writing
from src.learn import met

QUESTION = "What tells them apart?"


def _pole(db, row, side):
    """A form with the verse it stands in."""
    return {"form": row[f"form_{side}"], "sound": row[f"sound_{side}"], "shows": row[f"shows_{side}"], "at": row[f"at_{side}"], "word": row[f"lemma_{side}"], "verse": verse(db, row[f"verse_{side}"])}


def show(row, way="mixed"):
    """What is on the screen at first: two forms and the question. The mark is not in it."""
    return {"key": row["key"], "question": QUESTION, "way": way, "forms": [[row["form_a"], row["sound_a"]], [row["form_b"], row["sound_b"]]]}


def mark(db, mine, key):
    """What comes after your words: the mark, the two meanings, a verse for each, the lesson that explains it, and what you said last time."""
    row = db.execute("SELECT * FROM contrast WHERE key = ?", (key,)).fetchone()
    if not row:
        return None
    last = mine.execute("SELECT words, time FROM turn WHERE item = ? AND words != '' ORDER BY number DESC LIMIT 1", ("pair:" + key,)).fetchone()
    title = db.execute("SELECT title FROM lesson WHERE number = ?", (row["lesson"],)).fetchone()["title"]
    return {"key": key, "mark": row["mark"], "poles": [_pole(db, row, "a"), _pole(db, row, "b")], "lesson": [row["lesson"], title], "before": [last["words"], last["time"][:10]] if last else None}


def choose(db, mine, key, words, clear, today, way="mixed"):
    """The person says clear or again. Their words are kept as they wrote them. Returns the day it comes back."""
    row = db.execute("SELECT lemma_a, lemma_b FROM contrast WHERE key = ?", (key,)).fetchone()
    if not row:
        raise ValueError("There is no such pair.")
    with writing(mine):
        mine.execute("INSERT INTO turn (time, item, words, chose, way) VALUES (?, ?, ?, ?, ?)", (now(), "pair:" + key, words.strip()[:500], "clear" if clear else "again", way))
    met.see(mine, [f"word:H{n}" for n in {row["lemma_a"], row["lemma_b"]} if n], today)
    return met.set_aside(mine, "pair:" + key, clear, today)

