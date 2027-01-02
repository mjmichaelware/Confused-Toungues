"""Verses you can read now, and how much of a chapter the words you have met would open. Both describe the text and not the reader."""

import json

from src.data.books import title
from src.learn import met

SHORTEST, LONGEST = 3, 12  # written words in a verse that is offered


def unknown(db, numbers):
    """verse -> how many different words in it are not among these numbers. Names are never counted. A verse that is not in the answer has none."""
    return dict(db.execute("SELECT verse, count(DISTINCT lemma) FROM use WHERE language = 'H' AND lemma IN (SELECT number FROM lemma WHERE language = 'H' AND rank IS NOT NULL "
                           "AND number NOT IN (SELECT value FROM json_each(?))) GROUP BY verse", (json.dumps(sorted(numbers)),)).fetchall())


def _tag(row):
    return {"number": row["number"], "word": row["form"], "sound": row["sound"], "gloss": row["gloss"]}


def _offer(db, ref, numbers):
    rows = db.execute("SELECT DISTINCT l.number, l.form, l.sound, l.gloss, l.rank, l.name FROM use u JOIN lemma l ON l.language = 'H' AND l.number = u.lemma WHERE u.language = 'H' AND u.verse = ?", (ref,)).fetchall()
    return {"verse": ref, "title": title(ref), "new": [_tag(r) for r in rows if r["rank"] and r["number"] not in numbers], "names": [_tag(r) for r in rows if r["name"]]}


def verses(db, mine, many=3):
    """Verses with one new word at most, the ones with a new word first, from different chapters, and none that was read already."""
    numbers, read = met.words(mine), met.names(mine, "verse")
    lacking, rows = unknown(db, numbers), []
    for r in db.execute("SELECT v.id, v.book, v.chapter, count(*) AS size FROM verse v JOIN word w ON w.verse = v.id WHERE plane = 'hebrew' GROUP BY v.id HAVING size BETWEEN ? AND ? ORDER BY place", (SHORTEST, LONGEST)):
        new = lacking.get(r["id"], 0)
        if new < 2 and r["id"] not in read:
            rows.append((1 - new, r["size"], r["id"], f"{r['book']}.{r['chapter']}"))
    out, chapters = [], set()
    for _, _, ref, chapter in sorted(rows):
        if chapter not in chapters:
            chapters.add(chapter)
            out.append(_offer(db, ref, numbers))
            if len(out) == many:
                break
    return out


def share(db, mine, book, chapter):
    """What a chapter asks of a reader: its running words, leaving names out, and how many of them have been met."""
    numbers, all_, had = met.words(mine), 0, 0
    for r in db.execute("SELECT u.lemma, count(*) AS n FROM use u JOIN lemma l ON l.language = 'H' AND l.number = u.lemma WHERE u.language = 'H' AND l.rank IS NOT NULL AND u.verse LIKE ? GROUP BY u.lemma", (f"{book}.{chapter}.%",)):
        all_ += r["n"]
        had += r["n"] * (r["lemma"] in numbers)
    return {"words": all_, "met": had, "line": f"{title(f'{book}.{chapter}')} has {all_:,} words besides its names. {had:,} of them are words you have met."}
