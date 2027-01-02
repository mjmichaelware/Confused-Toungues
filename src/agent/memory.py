"""It remembers what you asked and not who you are. The questions stay on this phone, in a table of their own, and one tap erases them."""

import contextlib
import json
import sqlite3

from src.claim.history import now
from src.data.store import writing

WAYS = ("typed", "spoken", "photo", "shared")


def keep(mine, text, way="typed"):
    """One question. Returns its number, which is all the log is told."""
    with writing(mine):
        return mine.execute("INSERT INTO asked (time, text, way) VALUES (?, ?, ?)", (now(), text[:300], way if way in WAYS else "typed")).lastrowid


def found(mine, number, address):
    """Where the answer stands in the book, so that it can be opened again."""
    with writing(mine):
        mine.execute("UPDATE asked SET found = ?, opened = ? WHERE number = ?", (address, json.dumps([address] if address else []), number))


def opened(mine, number, address):
    """An entry the person opened from an answer."""
    row = mine.execute("SELECT opened FROM asked WHERE number = ?", (number,)).fetchone()
    if row and address not in (held := json.loads(row["opened"])):
        with writing(mine):
            mine.execute("UPDATE asked SET opened = ? WHERE number = ?", (json.dumps([*held, address][:50]), number))


def every(mine, many=50):
    """The newest first: [{number, time, text, way, found, opened}]"""
    return [dict(r) | {"opened": json.loads(r["opened"])} for r in mine.execute("SELECT * FROM asked ORDER BY number DESC LIMIT ?", (many,))]


def _clean(db):
    """Questions, and the proposed answers to them that the person never kept."""
    gone = db.execute("DELETE FROM asked").rowcount
    db.execute("DELETE FROM change WHERE entry IN (SELECT number FROM entry WHERE state = 'proposed')")
    db.execute("DELETE FROM entry WHERE state = 'proposed'")
    return gone


def erase(mine, copies=()):
    """All of it, at once, here and in the nightly copies on this phone. Returns how many questions are gone."""
    with writing(mine):
        gone = _clean(mine)
    mine.execute("VACUUM")  # without this the words would still lie in the file
    mine.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    for at in copies:
        with contextlib.closing(sqlite3.connect(at)) as copy, contextlib.suppress(sqlite3.OperationalError):  # a copy from before this table has nothing to erase
            _clean(copy)
            copy.commit()
            copy.execute("VACUUM")
    return gone
