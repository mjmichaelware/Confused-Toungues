"""A chapter two ways: its text, ready to read, and what to know before you read it."""

import collections
import json
import math

from src.data.books import all_books, title
from src.data.clean import reading
from src.data.grammar import FORM
from src.lex.words import Words
from src.read import marks
from src.read.verse import COLUMNS, grammar, record

EARLY, LATER = 300, 800  # the word pages in the book end at 800
ETNAHTA = "\u0591"
BESIDE = ("kjv", "web")  # the two versions a chapter carries; a single verse has all five


def books(db):
    """[[book, English name, plane, [verses in each chapter]]] in Bible order, in the numbers of the original text."""
    rows = db.execute("SELECT book, chapter, count(*) AS verses, min(plane) AS plane FROM verse GROUP BY book, chapter ORDER BY min(place)").fetchall()
    size, plane = {}, {}
    for row in rows:
        size.setdefault(row["book"], []).append(row["verses"])
        plane.setdefault(row["book"], "greek" if row["plane"] == "greek" else "hebrew")
    return [[b.osis, b.english, plane[b.osis], size[b.osis]] for b in all_books() if b.osis in size]


def _by_verse(rows):
    out = collections.defaultdict(list)
    for row in rows:
        out[row["verse"]].append(row)
    return out


def chapter(db, book, number):
    """Every verse of a chapter with its words, marks and English; None when there is no such chapter."""
    verses = db.execute("SELECT * FROM verse WHERE book = ? AND chapter = ? ORDER BY place", (book, number)).fetchall()
    if not verses:
        return None
    here = "SELECT id FROM verse WHERE book = ? AND chapter = ?"
    words = _by_verse(db.execute(f"SELECT {COLUMNS} FROM word WHERE verse IN ({here}) ORDER BY verse, position", (book, number)))
    margin = _by_verse(db.execute(f"SELECT * FROM margin WHERE verse IN ({here}) ORDER BY position", (book, number)))
    said, english, codes = collections.defaultdict(list), collections.defaultdict(dict), {}
    for r in db.execute(f"SELECT v.verse, c.number, c.claim FROM claim_verse v JOIN claim c ON c.number = v.claim WHERE v.verse IN ({here}) ORDER BY v.place, c.number", (book, number)):
        said[r["verse"]].append([r["number"], r["claim"]])
    for r in db.execute(f"SELECT plane, verse, text FROM version WHERE plane IN {BESIDE} AND verse IN (SELECT english_id FROM verse WHERE book = ? AND chapter = ?)", (book, number)):
        english[r["verse"]][r["plane"]] = r["text"]
    around = [db.execute("SELECT book || '.' || chapter AS at FROM verse WHERE place = ?", (p,)).fetchone() for p in (verses[0]["place"] - 1, verses[-1]["place"] + 1)]
    titles = marks.titles(db, number) if book == "Ps" else ()
    out = [record(v, words[v["id"]], margin[v["id"]], codes, titles, said[v["id"]], english[v["english_id"]]) for v in verses]
    return {"book": book, "chapter": number, "title": title(f"{book}.{number}"), "before": around[0] and around[0]["at"], "after": around[1] and around[1]["at"],
            "grammar": [grammar(*code) for code in codes], "verses": out}


def plain(body, verse=None):
    """The same record as lines of text, for a browser with scripts off and for the command line."""
    for row in body["verses"]:
        if verse in (None, row["id"]):
            yield title(row["id"]), "".join(w[0] + w[1] for w in row["words"]).strip(), " ".join(w[2] for w in row["words"]), row["versions"].get("kjv", "")


def order(db):
    """Every chapter by how easy its words are: more common words first, shorter verses first, Aramaic last. The same order is printed in the book."""
    known = {r["at"]: r for r in db.execute(
        f"SELECT v.book || '.' || v.chapter AS at, sum(rank <= {EARLY}) AS early, sum(rank <= {LATER}) AS later, count(rank) AS plain, count(*) AS every, sum(l.name) AS names "
        "FROM use u JOIN verse v ON v.id = u.verse JOIN lemma l ON l.language = 'H' AND l.number = u.lemma WHERE u.language = 'H' GROUP BY v.book, v.chapter")}
    rows = []
    for r in db.execute("SELECT v.book, v.chapter, count(*) AS words, count(DISTINCT v.id) AS verses, avg(w.grammar LIKE 'A%') AS aramaic FROM word w JOIN verse v ON v.id = w.verse "
                        "WHERE plane != 'greek' GROUP BY v.book, v.chapter"):
        k = known[f"{r['book']}.{r['chapter']}"]
        early, later, names = 100 * (k["early"] or 0) / max(1, k["plain"]), 100 * (k["later"] or 0) / max(1, k["plain"]), 100 * k["names"] / max(1, k["every"])
        rows.append((r["aramaic"] > .3, -(early + .5 * later - .8 * r["words"] / r["verses"] - names), f"{r['book']}.{r['chapter']}", r["book"], r["chapter"], round(early, 1), r["words"]))
    db.executemany("INSERT INTO path VALUES (?, ?, ?, ?, ?)", ((place, *row[3:]) for place, row in enumerate(sorted(rows), 1)))
    return len(rows)


def build(db):
    """What to know before you read, for every Hebrew chapter. Needs the word list and the reading order. Returns how many."""
    words, place = Words(db), {(r["book"], r["chapter"]): r["place"] for r in db.execute("SELECT * FROM path")}
    verses, shapes, rests = collections.defaultdict(list), collections.defaultdict(collections.Counter), {}
    for r in db.execute("SELECT id, book, chapter FROM verse WHERE plane != 'greek' ORDER BY place"):
        verses[r["book"], r["chapter"]].append(r["id"])
    for verse, shape in db.execute("SELECT verse, substr(tag, 3, 1) FROM use u JOIN verse v ON v.id = u.verse WHERE language = 'H' AND tag LIKE 'V__%' ORDER BY v.place, position, part"):
        shapes[verse][shape] += 1
    for verse, at in db.execute("SELECT verse, min(position) FROM word WHERE instr(text, ?) GROUP BY verse", (ETNAHTA,)):
        rests[verse] = at
    aramaic = dict(db.execute("SELECT verse, count(*) FROM word WHERE grammar LIKE 'A%' GROUP BY verse").fetchall())
    counts = {at: collections.Counter(n for v in ids for n in words.numbers[v] if n in words.lemma and not words.lemma[n]["name"]) for at, ids in verses.items()}
    spread = collections.Counter(n for found in counts.values() for n in found)
    rows = [(*at, json.dumps(_about(words, ids, counts[at], spread, shapes, rests, aramaic) | {"place": place[at], "of": len(place)}, ensure_ascii=False, separators=(",", ":"))) for at, ids in verses.items()]
    db.executemany("INSERT INTO about VALUES (?, ?, ?)", rows)
    return len(rows)


def _about(words, ids, count, spread, shapes, rests, aramaic):
    rank, known = words.rank, [n for v in ids for n in words.numbers[v] if n in words.rank]
    size, every = sum(words.length[v] for v in ids), sum(n in words.lemma for v in ids for n in words.numbers[v])
    share = lambda top: 100 * sum(rank[n] <= top for n in known) / max(1, len(known))  # noqa: E731
    shape = sum((shapes[v] for v in ids), collections.Counter())
    rested = [v for v in ids if v in rests]
    own = sorted(count, key=lambda n: (-count[n] * math.log2(len(words.chapters) / spread[n]), n))[:4]
    only = [n for n in sorted(count, key=lambda n: rank.get(n, 9999)) if spread[n] == 1 and len(words.uses[n]) == count[n]]
    learn = [n for n, _ in sorted(count.items(), key=lambda x: (-x[1], x[0])) if EARLY < rank.get(n, 9999) <= LATER][:6]
    return {"verses": len(ids), "words": size, "different": len(count), "long": size / len(ids), "aramaic": sum(aramaic.get(v, 0) for v in ids) / size, "names": 100 * (1 - count.total() / max(1, every)),
            "early": share(EARLY), "later": share(LATER), "shapes": [[FORM.get(k, k), 100 * n / shape.total()] for k, n in shape.most_common(3)],
            "rests": [len(rested), 100 * sum(rests[v] for v in rested) / max(1, sum(words.length[v] for v in rested))],
            "own": [dict(words.tag(n), times=count[n]) for n in own], "only": {"count": len(only), "words": [words.tag(n) for n in only[:3]]}, "learn": [words.tag(n) for n in learn],
            "start": _start(words, ids)}


def _start(words, ids):
    """The verse to begin with: the one whose hardest word is commonest, when it is short enough."""
    best = None
    for v in ids:
        known = [words.rank[n] for n in words.numbers[v] if n in words.rank]
        if words.length[v] >= 3 and known:
            key = (max(known) + 200 * (len(words.numbers[v]) - len(known)) + 6 * words.length[v], v)
            best = min(best or key, key)
    return best[1] if best and words.length[best[1]] <= 16 else None


def about(db, book, number):
    """The page to open before you read: the finished facts, the strongest tie to another chapter, and the verse to begin with."""
    row = db.execute("SELECT body FROM about WHERE book = ? AND chapter = ?", (book, number)).fetchone()
    if not row:
        return None
    body = json.loads(row["body"])
    far = db.execute("SELECT l.* FROM link l JOIN verse a ON a.id = verse_a JOIN verse b ON b.id = verse_b WHERE l.plane = 'verse' AND l.language = 'H' AND (a.book, a.chapter) != (b.book, b.chapter) "
                     "AND ((a.book = ?1 AND a.chapter = ?2) OR (b.book = ?1 AND b.chapter = ?2)) ORDER BY bits DESC, a.place, b.place LIMIT 1", (book, number)).fetchone()
    if far:
        ours = far["verse_a"].startswith(f"{book}.{number}.")
        body["reaches"] = {"from": far["verse_a" if ours else "verse_b"], "to": far["verse_b" if ours else "verse_a"], "bits": far["bits"], "shared": json.loads(far["shared"])}
    if body["start"]:
        body["start"] = {"verse": body["start"], "title": title(body["start"]), "words": [[reading(r["text"]), r["after"], r["sound"]] for r in db.execute("SELECT text, after, sound FROM word WHERE verse = ? ORDER BY position", (body["start"],))]}
    return {"book": book, "chapter": number, "title": title(f"{book}.{number}")} | body
