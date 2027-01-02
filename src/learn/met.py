"""What you have met and when to meet it again. It holds no measure of you: only the first time, the last time, how often, and the next time."""

import datetime

from src.data.store import writing

GAPS = (1, 3, 7, 16, 35, 90)  # days
WAITING = 30  # the most that may wait on one day


def day(date):
    return date.isoformat()


def _see(mine, item, today):
    mine.execute("INSERT INTO met (item, first_time, last_time, times_seen) VALUES (?1, ?2, ?2, 1) "
                 "ON CONFLICT (item) DO UPDATE SET last_time = ?2, times_seen = times_seen + 1", (item, day(today)))


def see(mine, items, today):
    """Note that things were met. Items are word:H430, lesson:3, verse:Gen.1.1, pair:..., claim:16."""
    with writing(mine):
        for item in items:
            _see(mine, item, today)


def set_aside(mine, item, clear, today):
    """The person's own word decides: clear moves on to the next longer gap, and again brings it back tomorrow. Returns the next day."""
    with writing(mine):
        row = mine.execute("SELECT gap FROM met WHERE item = ?", (item,)).fetchone()
        before = row["gap"] if row else 0
        gap = next((g for g in GAPS if g > before), GAPS[-1]) if clear else GAPS[0]
        _see(mine, item, today)
        then = today + datetime.timedelta(days=gap)
        mine.execute("UPDATE met SET next_time = ?, gap = ? WHERE item = ?", (day(then), gap, item))
    return then


def waiting(mine, kind, today):
    """Items of one kind whose day has come, longest waiting first. After a week away the rest are spread over the days ahead."""
    due = [r["item"] for r in mine.execute("SELECT item FROM met WHERE item LIKE ? AND next_time <= ? ORDER BY next_time, last_time, item", (kind + ":%", day(today)))]
    if len(due) > WAITING:
        planned = {r["next_time"]: r["n"] for r in mine.execute("SELECT next_time, count(*) AS n FROM met WHERE item LIKE ? AND next_time > ? GROUP BY next_time", (kind + ":%", day(today)))}
        then = today + datetime.timedelta(days=1)
        with writing(mine):
            for item in due[WAITING:]:
                while planned.get(day(then), 0) >= WAITING:
                    then += datetime.timedelta(days=1)
                planned[day(then)] = planned.get(day(then), 0) + 1
                mine.execute("UPDATE met SET next_time = ? WHERE item = ?", (day(then), item))
    return due[:WAITING]


def names(mine, kind):
    """The items of one kind that were ever met, without the kind: {'H430', ...}"""
    return {r["item"][len(kind) + 1:] for r in mine.execute("SELECT item FROM met WHERE item LIKE ?", (kind + ":%",))}


def words(mine):
    """The numbers of the Hebrew words that were met."""
    return {int(name[1:]) for name in names(mine, "word") if name[:1] == "H"}


def lessons(mine):
    return {int(name) for name in names(mine, "lesson")}
