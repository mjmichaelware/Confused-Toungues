"""The goal is talking with people: you hear a claim the way people say it, answer it aloud, then set your answer beside the page."""

import functools
import itertools
import json
from pathlib import Path

from src.learn import met

SIDES = Path(__file__).with_name("sides.json")
SHOWN = ("Did you open the verse?", "Did you say what the word is and where else it is used?", "Did you say what the verse does not say?", "Did you stop there?")


@functools.cache
def sides():
    """claim -> two readings of it, each in words that the people who hold it would use"""
    return {row["claim"]: row["readings"] for row in json.loads(SIDES.read_text(encoding="utf-8"))}


def _order(db):
    """Claims dealt out one from each part of the book in turn, so that a week is not all Genesis."""
    piles = {}
    for r in db.execute("SELECT number, section FROM claim ORDER BY number"):
        piles.setdefault(r["section"], []).append(r["number"])
    return [n for row in itertools.zip_longest(*piles.values()) for n in row if n]


def next_claims(db, mine, today, many):
    """Claims whose day has come, then new ones."""
    due = [int(item.split(":")[1]) for item in met.waiting(mine, "claim", today)][:many]
    seen = met.names(mine, "claim")
    return due + [n for n in _order(db) if str(n) not in seen][:many - len(due)]


def hear(db, number):
    """What someone says to you. The book's own wording is used when nobody's is written down."""
    row = db.execute("SELECT claim FROM claim WHERE number = ?", (number,)).fetchone()
    if not row:
        return None
    said = [r["text"] for r in db.execute("SELECT text FROM wording WHERE claim = ? ORDER BY length(text) DESC, text", (number,))]
    return {"number": number, "heard": (said or [row["claim"]])[0], "claim": row["claim"], "then": SHOWN, "two": row["claim"] in sides()}


def two(db, number):
    """Both readings of a claim people differ about, or None. The page asks which one you hold and gives you the other to say in its own words."""
    row = db.execute("SELECT claim FROM claim WHERE number = ?", (number,)).fetchone()
    return sides().get(row["claim"]) if row else None
