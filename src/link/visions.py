"""Ezekiel beside Revelation: two chapters, and the Greek words they have in common. Which chapters stand together is counted, not chosen."""

import collections

from src.data.books import title
from src.link import pair
from src.read.verse import COLUMNS, words

LEFT, RIGHT, MOST = "Ezek", "Rev", 10


def pages(db):
    """[[left chapter, right chapter, [titles], links]], the two that share most first. Each chapter of Revelation comes once, beside the chapter of Ezekiel it shares most with."""
    found, out = collections.defaultdict(lambda: [0.0, 0]), {}
    for r in db.execute("SELECT a.chapter AS here, b.chapter AS there, l.bits FROM link l JOIN verse a ON a.id = l.verse_a JOIN verse b ON b.id = l.verse_b "
                        "WHERE a.book = ? AND b.book = ? AND l.plane = 'verse'", (LEFT, RIGHT)):
        sums = found[r["here"], r["there"]]
        sums[0], sums[1] = sums[0] + r["bits"], sums[1] + 1
    for (here, there), (_, links) in sorted(found.items(), key=lambda x: (-x[1][0], x[0])):
        out.setdefault(there, [f"{LEFT}.{here}", f"{RIGHT}.{there}", [title(f"{LEFT}.{here}"), title(f"{RIGHT}.{there}")], links])
    return list(out.values())[:MOST]


def page(db, a, b):
    """{titles, words: {G number: {form, sound}}, sides: [[{id, number, words, kjv, held: {G number: [places]}}], the same]}, or None.

    held has the words that stand in both chapters and are rare enough to prove a link. In the Hebrew chapter the places are those of the Hebrew words behind the Greek.
    """
    sides = [db.execute("SELECT v.id, v.number, v.english_id, t.text AS kjv FROM verse v LEFT JOIN version t ON t.plane = 'kjv' AND t.verse = v.english_id WHERE v.book = ? AND v.chapter = ? ORDER BY v.place",
                        name.split(".")).fetchall() for name in (a, b)]
    if not all(sides):
        return None
    with pair.finder(db) as roads:
        held = [{r["id"]: {w for w in roads.words(r["id"]) if w[0] == "G"} for r in side} for side in sides]
        first, second = (roads.side(side[0]["id"]) for side in sides)
        both = {w for w in set().union(*held[0].values()) & set().union(*held[1].values()) if roads.bits(w, first, second)}
        out = [[{"id": r["id"], "number": r["number"], "kjv": r["kjv"] or "", "words": words(db.execute(f"SELECT {COLUMNS} FROM word WHERE verse = ? ORDER BY position", (r["id"],))),
                 "held": {w: at for w in sorted(mine[r["id"]] & both) if (at := roads.stands(r["id"], w))}} for r in side] for side, mine in zip(sides, held)]
    return {"titles": [title(a), title(b)], "words": {f"G{r['number']}": {"form": r["form"], "sound": r["sound"]} for r in db.execute("SELECT number, form, sound FROM lemma WHERE language = 'G'") if f"G{r['number']}" in both}, "sides": out}
