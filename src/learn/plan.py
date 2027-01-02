"""What comes next: the order of the chapters, and a week of six days and a rest.

Nothing in a plan carries a date from before. It is made from what has been done, so a day that was missed simply comes next.
"""

import collections
import datetime

from src.data.books import title
from src.data.store import writing
from src.learn import answer_drill, met, pick, ready

FIRST = "Gen.22 Ruth.1 Ruth.2 Ruth.3 Ruth.4 Jonah.1 Jonah.2 Jonah.3 Jonah.4 1Sam.3 Gen.37 Gen.38 Gen.39 Gen.40 Gen.41 Gen.42 Gen.43 Gen.44 Gen.45".split()  # as in lesson 54
LAST = ("Hos", "Job")  # the hardest Hebrew in the Bible
REST = 5  # Saturday; the person may choose another
CLAIMS = (2, 2, 2, 2, 1, 1)  # ten a week
READS_FROM = 10  # the lesson in which the first verse is read


def build(db):
    """Every chapter by how easy its words are: more common words first, shorter verses first, Aramaic last. The same order is printed in the book."""
    known = collections.defaultdict(collections.Counter)
    for r in db.execute("SELECT v.book || '.' || v.chapter AS at, sum(rank <= 300) AS early, sum(rank <= 800) AS later, count(rank) AS plain, count(*) AS every, sum(l.name) AS names "
                        "FROM use u JOIN verse v ON v.id = u.verse JOIN lemma l ON l.language = 'H' AND l.number = u.lemma WHERE u.language = 'H' GROUP BY v.book, v.chapter"):
        known[r["at"]] = r
    rows = []
    for r in db.execute("SELECT v.book, v.chapter, count(*) AS words, count(DISTINCT v.id) AS verses, avg(w.grammar LIKE 'A%') AS aramaic FROM word w JOIN verse v ON v.id = w.verse WHERE plane != 'greek' GROUP BY v.book, v.chapter"):
        k = known[f"{r['book']}.{r['chapter']}"]
        early, later, plain = 100 * (k["early"] or 0) / max(1, k["plain"]), 100 * (k["later"] or 0) / max(1, k["plain"]), 100 * k["names"] / max(1, k["every"])
        rows.append((r["aramaic"] > .3, -(early + .5 * later - .8 * r["words"] / r["verses"] - plain), f"{r['book']}.{r['chapter']}", r["book"], r["chapter"], round(early, 1), r["words"]))
    db.executemany("INSERT INTO path VALUES (?, ?, ?, ?, ?)", ((place, *row[3:]) for place, row in enumerate(sorted(rows), 1)))
    return len(rows)


def path(db):
    """The chapters in the order to read them: the hand-chosen stories, then the easiest words, then Hosea and Job."""
    rest = [f"{r['book']}.{r['chapter']}" for r in db.execute("SELECT book, chapter FROM path ORDER BY place")]
    rest = [c for c in rest if c not in FIRST]
    return FIRST + [c for c in rest if c.split(".")[0] not in LAST] + [c for c in rest if c.split(".")[0] in LAST]


def next_chapter(db, mine):
    """The first chapter on the path that was neither read nor skipped."""
    past = met.names(mine, "chapter") | met.names(mine, "skip")
    at = next((c for c in path(db) if c not in past), None)
    return at and {"chapter": at, "title": title(at), **ready.share(db, mine, *at.split("."))}


def skip(mine, chapter, today):
    """Easy words can make a dull chapter. Skipping is free, and the chapter stays in the book."""
    met.see(mine, ["skip:" + chapter], today)


def rest_day(mine):
    row = mine.execute("SELECT value FROM setting WHERE name = 'rest day'").fetchone()
    return int(row["value"]) if row else REST


def choose_rest_day(mine, weekday):
    """0 is Monday and 6 is Sunday."""
    if weekday not in range(7):
        raise ValueError("A week has seven days.")
    with writing(mine):
        mine.execute("INSERT INTO setting VALUES ('rest day', ?1) ON CONFLICT (name) DO UPDATE SET value = ?1", (str(weekday),))


def week(db, mine, today):
    """Seven days from today. Each has a lesson, pairs, a reading and claims, except the day of rest, which has nothing in it."""
    done, rest = met.lessons(mine), rest_day(mine)
    left = [dict(r) for r in db.execute("SELECT number, title FROM lesson ORDER BY number") if r["number"] not in done]
    out, working = [], 0
    for ahead in range(7):
        date = today + datetime.timedelta(days=ahead)
        row = {"date": date.isoformat(), "day": f"{date:%A}", "rest": date.weekday() == rest}
        if not row["rest"]:
            lesson = left[working] if working < len(left) else None
            reached = lesson["number"] if lesson else 99
            row |= {"lesson": lesson, "pairs": pick.SIZE if done or working else 0, "reading": reached > READS_FROM, "claims": CLAIMS[working] if reached > READS_FROM else 0}
            working += 1
        out.append(row)
    return out


def today(db, mine, date):
    """The first day of the week, with its pairs, verses, chapter and claims named."""
    day = week(db, mine, date)[0]
    if day["rest"]:
        return day | {"line": "A day of rest. Nothing is waiting."}
    count = len(pick.sitting(db, mine, date))
    return day | {"pairs": count, "verses": ready.verses(db, mine) if day["reading"] else [], "chapter": next_chapter(db, mine) if day["reading"] else None,
                  "claims": [[n, db.execute("SELECT claim FROM claim WHERE number = ?", (n,)).fetchone()["claim"]] for n in answer_drill.next_claims(db, mine, date, day["claims"])]}
