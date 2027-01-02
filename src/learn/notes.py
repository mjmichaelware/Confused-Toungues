"""Your own notes, by verse, on this phone only. They are kept apart from the book's facts and never shown as one of them."""

from src.claim.history import now
from src.data.store import writing

LONGEST = 5000


def put(mine, verse, text):
    """Keep a note beside a verse. Returns its number."""
    text = text.strip()[:LONGEST]
    if not text:
        raise ValueError("Write something first.")
    with writing(mine):
        return mine.execute("INSERT INTO note (time, verse, text) VALUES (?, ?, ?)", (now(), verse, text)).lastrowid


def of(mine, verse):
    return [{"number": r["number"], "time": r["time"][:10], "text": r["text"], "whose": "yours"} for r in mine.execute("SELECT * FROM note WHERE verse = ? ORDER BY number", (verse,))]


def every(mine):
    return [{"number": r["number"], "time": r["time"][:10], "verse": r["verse"], "text": r["text"], "whose": "yours"} for r in mine.execute("SELECT * FROM note ORDER BY number DESC")]


def take_out(mine, number):
    """Only a person calls this, from a button beside the note."""
    with writing(mine):
        return mine.execute("DELETE FROM note WHERE number = ?", (number,)).rowcount
