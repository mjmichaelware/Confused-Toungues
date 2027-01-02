"""The trainer as a voice. One question at a time: it asks, waits for your words, shows the mark and keeps what you said. It never tells you how you did."""

from src.agent.task import Task
from src.data.store import choose, setting
from src.learn import pick, turn

OPEN = "asker open"  # the key of the pair that waits for an answer, and how it was chosen


def ask(db, mine, today):
    """{say, turn}: the question that is still open, or the next one. None when nothing waits."""
    key, _, way = setting(mine, OPEN).partition(" ")
    row = key and db.execute("SELECT * FROM contrast WHERE key = ?", (key,)).fetchone()
    if not row:
        row, way = next(iter(pick.sitting(db, mine, today)), (None, ""))
        if not row:
            return None
        choose(mine, OPEN, f"{row['key']} {way}")
    return {"say": f"{row['sound_a']}. {row['sound_b']}. {turn.QUESTION}", "turn": turn.show(row, way or "mixed")}


def _still(mine, key):
    """The way of the open question. An answer to any other is refused, so that two questions never run at once."""
    held, _, way = setting(mine, OPEN).partition(" ")
    if not key or held != key:
        raise ValueError("Another question is open. Answer that one first.")
    return way or "mixed"


def show(db, mine, key):
    """The mark, said after your words and never before them."""
    _still(mine, key)
    found = turn.mark(db, mine, key)
    a, b = found["poles"]
    return found | {"say": f"{found['mark']}. {a['sound']}, {a['shows']}. {b['sound']}, {b['shows']}."}


def close(kernel, key, words, clear, today):
    """Your word that it is clear, or that it should come again. One line in the log, and the next question may be asked. Returns the day it comes back."""
    way, out = _still(kernel.mine, key), {}

    def do():
        out["back"] = turn.choose(kernel.db, kernel.mine, key, words, clear, today, way)
        choose(kernel.mine, OPEN, "")
        return f"It comes back on {out['back']:%A, %B} {out['back'].day}."
    said = kernel.one(Task("asker", key, "answer", "Ask you about one pair.", ("table:turn", "table:met", "table:setting"), lambda: not setting(kernel.mine, OPEN), do))
    if not out:
        raise ValueError(said)
    return out["back"]
