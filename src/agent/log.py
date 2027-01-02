"""What is written is what happened. Rows are only ever added, and each holds the hash of the row before, so a changed row shows."""

import hashlib
import json

from src.claim.history import now
from src.data.store import setting, writing

HEAD, CHECKED, BROKEN = "log head", "log checked", "log broken"  # the last row with its hash; how far the chain was last walked; the row where it broke
START = "0" * 64
COLUMNS = ("number", "time", "who", "plan", "task", "touches", "effect", "of", "prev_hash")


class Broken(Exception):
    """The chain does not hold. Nothing more is written until the person has looked."""


def _hash(row):
    return hashlib.sha256(json.dumps([row[c] for c in COLUMNS], ensure_ascii=False).encode()).hexdigest()


def _at(mine, name):
    """(number, hash) as kept beside the log."""
    number, _, held = setting(mine, name, f"0 {START}").partition(" ")
    return int(number), held


def _put(mine, name, number, held):
    mine.execute("INSERT OR REPLACE INTO setting VALUES (?, ?)", (name, f"{number} {held}"))


def add(mine, who, plan, task="", touches=(), effect=None, of=None):
    """One row: a plan, or the effect of the plan numbered of. Returns its number. Two programs may add at once; each waits for the other."""
    with writing(mine):
        if setting(mine, BROKEN):
            raise Broken(line(setting(mine, BROKEN)))
        last, held = _at(mine, HEAD)
        row = dict(zip(COLUMNS, (last + 1, now(), who, plan, task, json.dumps(sorted(touches)), effect, of, held)))
        mine.execute("INSERT INTO event VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", tuple(row.values()))
        _put(mine, HEAD, row["number"], _hash(row))
    return row["number"]


def check(mine, whole=False):
    """The number of the first row that does not fit, or None. A daily check goes on from the last one; a whole check starts at the first row."""
    number, held = (0, START) if whole else _at(mine, CHECKED)
    wrong = None
    for row in mine.execute("SELECT * FROM event WHERE number > ? ORDER BY number", (number,)):
        if row["number"] != number + 1 or row["prev_hash"] != held:
            wrong = number if row["number"] == number + 1 and number else number + 1
            break
        number, held = row["number"], _hash(row)
    if wrong is None and (number, held) != _at(mine, HEAD):
        wrong = number
    with writing(mine):
        if wrong is None:
            _put(mine, CHECKED, number, held)
        else:
            mine.execute("INSERT OR REPLACE INTO setting VALUES (?, ?)", (BROKEN, str(wrong)))
    return wrong


def line(row):
    return f"Row {row} of the log is not as it was written. The agent only reads until you have looked at it."


def start_over(mine, folder):
    """The person's choice after a break: the old rows go to a file beside the book, whole, and a new log begins."""
    rows = [dict(r) for r in mine.execute("SELECT * FROM event ORDER BY number")]
    at = folder / f"log until {now()[:19].replace(':', '.')}.json"
    at.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    guard = mine.execute("SELECT sql FROM sqlite_master WHERE name = 'event_stays'").fetchone()["sql"]
    with writing(mine):
        mine.execute("DROP TRIGGER event_stays")
        mine.execute("DELETE FROM event WHERE of IS NOT NULL")
        mine.execute("DELETE FROM event")
        mine.execute(guard)
        mine.execute("DELETE FROM setting WHERE name IN (?, ?, ?)", (HEAD, CHECKED, BROKEN))
    return at.name


def unfinished(mine):
    """Plans with no effect, oldest first."""
    return [dict(r) for r in mine.execute("SELECT * FROM event p WHERE of IS NULL AND NOT EXISTS (SELECT 1 FROM event e WHERE e.of = p.number) ORDER BY number")]


def days(mine, before=None, many=7):
    """[{day, acts: [{plan, effect, ...}]}], newest first. An act is a plan with its effect beside it."""
    found = [r[0] for r in mine.execute("SELECT DISTINCT date(time, 'localtime') AS day FROM event WHERE of IS NULL AND (?1 IS NULL OR date(time, 'localtime') < ?1) ORDER BY day DESC LIMIT ?2", (before, many))]
    out = []
    for day in found:
        rows = mine.execute("SELECT p.number, p.time, p.who, p.plan, p.touches, e.effect, e.time AS ended, e.touches AS touched FROM event p LEFT JOIN event e ON e.of = p.number "
                            "WHERE p.of IS NULL AND date(p.time, 'localtime') = ? ORDER BY p.number DESC", (day,))
        out.append({"day": day, "acts": [dict(r) | {"touches": json.loads(r["touches"]), "touched": json.loads(r["touched"] or "[]")} for r in rows]})
    return out
