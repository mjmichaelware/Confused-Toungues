"""Does mixing help this person? Half of the new pairs are mixed and half come one kind at a time; after thirty days the two ways are set side by side.

It measures the method. It runs only if the person starts it, and only the person sees it.
"""

import datetime
import hashlib
from math import comb

from src.data.store import writing

DAYS = 30
NAME = "method test began"


def start(mine, today):
    with writing(mine):
        mine.execute("INSERT OR IGNORE INTO setting VALUES (?, ?)", (NAME, today.isoformat()))


def stop(mine):
    with writing(mine):
        mine.execute("DELETE FROM setting WHERE name = ?", (NAME,))


def began(mine):
    row = mine.execute("SELECT value FROM setting WHERE name = ?", (NAME,)).fetchone()
    return datetime.date.fromisoformat(row["value"]) if row else None


def way(mine, key):
    """'mixed' or 'apart'. The set a pair belongs to comes from its own letters, so it never changes and nobody picks it."""
    return "apart" if began(mine) and hashlib.sha256(key.encode()).digest()[0] % 2 else "mixed"


def luck(a, all_a, b, all_b):
    """How often a gap this wide or wider would come from chance alone, if the two ways were the same."""
    total, clear = all_a + all_b, a + b
    each = {x: comb(all_a, x) * comb(all_b, clear - x) for x in range(max(0, clear - all_b), min(all_a, clear) + 1)}
    gap = abs(a / all_a - b / all_b)
    return sum(n for x, n in each.items() if abs(x / all_a - (clear - x) / all_b) >= gap - 1e-9) / comb(total, clear)


def report(mine, today):
    """None before the thirty days are over. Only second and later meetings count; the first time shows nothing about remembering."""
    first = began(mine)
    if not first or (today - first).days < DAYS:
        return None
    count = {"mixed": [0, 0], "apart": [0, 0]}
    for r in mine.execute("SELECT way, chose FROM turn t WHERE date(time) >= ? AND EXISTS (SELECT 1 FROM turn e WHERE e.item = t.item AND e.number < t.number)", (first.isoformat(),)):
        count[r["way"]][0] += r["chose"] == "clear"
        count[r["way"]][1] += 1
    (a, all_a), (b, all_b) = count["mixed"], count["apart"]
    if not all_a or not all_b:
        return {"line": "There are not enough returns yet to set the two ways side by side.", "mixed": count["mixed"], "apart": count["apart"], "luck": None}
    chance = luck(a, all_a, b, all_b)
    line = f"Mixed pairs came back clear {a} of {all_a} times. One kind at a time: {b} of {all_b}."
    line += " A gap like this would often come from chance alone." if chance > .05 else " A gap this wide would seldom come from chance."
    return {"line": line + " This is about the two ways of practicing.", "mixed": count["mixed"], "apart": count["apart"], "luck": chance}
