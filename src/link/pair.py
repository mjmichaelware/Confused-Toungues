"""What a page shows of two verses: every link behind a dot on a map, and the bridge between any two, each with its odds."""

import contextlib
import functools
import json
import threading

from src.data.books import title
from src.data.store import connect
from src.link import bridge, chance, tiles

NAMES = {"original": "Hebrew and Greek", "greek": "Greek", "latin": "Latin", "english": "English"}
BOOKS = {"original": "The Hebrew Bible and the New Testament as they were written", "greek": "The old Greek Bible and the New Testament", "latin": "The Latin Vulgate", "english": "The King James"}
ONE = threading.Lock()


def maps(db, folder):
    """What a map needs before its first sheet: which sheets hold anything, how many links stand at each height, real and by luck, and which links of the first map are lost on this one.

    gaps are the verse numbers that the Greek edition leaves out, by chapter, so that a place on the map can be turned into a verse.
    """
    found, gaps = chance.numbers()["maps"], {}
    for r in db.execute("SELECT book || '.' || chapter AS name, group_concat(number) AS held, max(number) AS last, count(*) AS n FROM verse GROUP BY book, chapter HAVING last > n"):
        gaps[r["name"]] = sorted(set(range(1, r["last"] + 1)) - set(map(int, r["held"].split(","))))
    return {"side": tiles.SIDE * tiles.SHEET, "gaps": gaps,
            "maps": {name: {"name": NAMES[name], "text": BOOKS[name], "sheets": tiles.sheets(folder, name), "sunk": found[name].get("sunk", []), **found[name]["falls"]} for name in tiles.LANGUAGES}}


def strongest(db, most=50):
    """[[verse, verse, bits]] of the whole Bible, the strongest first."""
    return [[r["verse_a"], r["verse_b"], round(r["bits"])] for r in db.execute("SELECT verse_a, verse_b, max(bits) AS bits FROM link WHERE plane != 'passage' GROUP BY verse_a, verse_b ORDER BY bits DESC, verse_a, verse_b LIMIT ?", (most,))]


def chapter(db, name, luck):
    """{odds, maps}: every link whose earlier verse is in this chapter. maps holds, for each map, "7-Ps.40.15": [[plane, language, bits, listed, sort, shared, place in odds]], the one that is drawn first.

    luck is the function that tells the odds of a row in the table of links.
    """
    if not db.execute("SELECT 1 FROM verse WHERE book = ? AND chapter = ?", name.split(".")).fetchone():
        return None
    said, out = {}, {name: {} for name in tiles.LANGUAGES}
    for r in db.execute("SELECT l.* FROM link l JOIN verse v ON v.id = l.verse_a WHERE v.book = ? AND v.chapter = ? ORDER BY v.place, l.verse_b", name.split(".")):
        row = [r["plane"], r["language"], r["bits"], r["listed"], r["sort"], json.loads(r["shared"]), said.setdefault(luck(r), len(said))]
        out["original"].setdefault(f"{r['verse_a'].rsplit('.', 1)[1]}-{r['verse_b']}", []).append(row)
    for rows in out["original"].values():
        rows.sort(key=lambda row: (row[2], tiles.TONGUES[row[1]], tiles.PLANES.index(row[0]), row[3]), reverse=True)  # as tiles.strongest chooses
    found = chance.numbers()["maps"]
    for r in db.execute("SELECT d.* FROM drawn d JOIN verse v ON v.id = d.verse_a WHERE v.book = ? AND v.chapter = ? ORDER BY v.place, d.verse_b", name.split(".")):
        falls, bits = found[r["map"]]["falls"], min(255, round(r["bits"]))
        odds = chance.odds(falls["real"][bits], falls["luck"][bits], 3)
        out[r["map"]][f"{r['verse_a'].rsplit('.', 1)[1]}-{r['verse_b']}"] = [["verse", r["map"], r["bits"], r["listed"], "", json.loads(r["shared"]), said.setdefault(odds, len(said))]]
    return {"odds": list(said), "maps": out}


@functools.lru_cache(maxsize=1)
def _finder(path):
    return bridge.Finder(connect(path, readonly=True))


@contextlib.contextmanager
def finder(db):
    """The one finder of this book, with its own open file, for as long as the program runs: getting it ready once is enough. Only one reader at a time, because two at once mix up each other's rows."""
    with ONE:
        yield _finder(db.execute("PRAGMA database_list").fetchone()["file"])


def between(db, a, b):
    """The bridge between two verses, in words a page can print: its steps, the proof words of each with the places where they stand, and how often luck builds one."""
    rate = chance.numbers()["bridge"]
    with finder(db) as roads:
        found = roads.bridge(a, b)
    lucky, tried = by_luck = [rate["bridged_by_luck"], rate["random_pairs"]]
    says = bridge.no(found, rate) if found["state"] == bridge.NONE else ""
    return found | {"id": f"bridge:{a}:{b}", "by_luck": by_luck, "says": says, "titles": [title(a), title(b)], "middle_title": title(found["middle"]["verse"]) if found["middle"] else "",
                    "odds": says or f"Luck alone builds a bridge between {lucky} of {tried} random pairs."}


def page(db, a, b):
    """The same with every step spelled out: {steps: [{a, b, bits, words: [{word, form, sound, gloss, at, there}]}], also: the way round by a third verse, common: words both have that are too few or too common to prove anything}."""
    found = between(db, a, b)

    def step(one, other, held):
        rows = [db.execute("SELECT form, sound, gloss FROM lemma WHERE language = ? AND number = ?", (w[0], int(w[1:]))).fetchone() for w in held["words"]]
        return {"a": one, "b": other, "bits": round(held["bits"], 1), "words": [{"word": w, **dict(r), "at": roads.stands(one, w), "there": roads.stands(other, w)} for w, r in zip(held["words"], rows) if r]}
    straight = found["direct"] or found["phrase"]
    with finder(db) as roads:
        direct = [step(a, b, straight)] if straight else []
        round_by = [step(a, found["middle"]["verse"], found["middle"]["first"]), step(found["middle"]["verse"], b, found["middle"]["second"])] if found["middle"] else []
        common = [] if straight else step(a, b, {"bits": 0, "words": [*found["shared"], *found["common"]]})["words"]
    return {name: found[name] for name in ("state", "titles", "middle_title", "odds", "by_luck")} | {"kind": "words" if found["direct"] else "phrase" if found["phrase"] else "", "steps": direct or round_by,
            "also": round_by if direct else [], "common": common}
