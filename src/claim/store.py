"""Checked claims into the book's database. Nothing unproved gets in."""

import json
from pathlib import Path

from src.claim.check import problems
from src.claim.fill import fill
from src.claim.read import claims

WORDINGS = Path(__file__).with_name("wordings.json")


class Unproved(Exception):
    """A claim failed a check."""


def build(db, every=None):
    """Replace all claims, so that one taken out of the files is gone from the book too. Returns how many."""
    every = claims() if every is None else every
    wrong = problems(db, every)
    if wrong:
        raise Unproved("\n".join(wrong))
    wordings = json.loads(WORDINGS.read_text(encoding="utf-8"))
    for table in ("claim_word", "claim_verse", "wording", "claim"):
        db.execute(f"DELETE FROM {table}")
    for number, c in enumerate(every, 1):
        db.execute("INSERT INTO claim VALUES (?, ?, ?, ?, ?, ?, ?)", (number, c["section"], c["claim"], *(fill(db, c.get(k, "")) for k in ("says", "does_not", "argued", "aloud"))))
        db.executemany("INSERT INTO claim_verse VALUES (?, ?, ?)", ((number, i, v) for i, v in enumerate(dict.fromkeys(c["verses"]))))
        rows = [("word", "", w) for w in c["words"]] + [("compare", "", w) for w in c["compare"]] + [("absent", place, w) for place, w in c["absent"]]
        db.executemany("INSERT INTO claim_word VALUES (?, ?, ?, ?, ?)", ((number, i, role, place, w) for i, (role, place, w) in enumerate(rows)))
        db.executemany("INSERT INTO wording VALUES (?, ?)", ((number, w) for w in wordings.get(c["claim"], ())))
    return len(every)


def get(db, number):
    """One claim with its verses and words, or None."""
    row = db.execute("SELECT * FROM claim WHERE number = ?", (number,)).fetchone()
    if not row:
        return None
    out = dict(row, verses=[r["verse"] for r in db.execute("SELECT verse FROM claim_verse WHERE claim = ? ORDER BY place", (number,))], words=[], compare=[], absent=[])
    for r in db.execute("SELECT role, inside, word FROM claim_word WHERE claim = ? ORDER BY place", (number,)):
        out[{"word": "words"}.get(r["role"], r["role"])].append([r["inside"], r["word"]] if r["role"] == "absent" else r["word"])
    return out


def listing(db):
    """[[section, [[number, claim]]]]"""
    out = {}
    for r in db.execute("SELECT number, section, claim FROM claim ORDER BY number"):
        out.setdefault(r["section"], []).append([r["number"], r["claim"]])
    return [[name, rows] for name, rows in out.items()]
