"""Gather the facts before anyone writes. Each fact has an id and says where it came from, and nothing else may be used in an answer."""

import json

from src.claim import store
from src.claim.beside import notes
from src.claim.find import find, tokens
from src.data.books import title
from src.data.clean import reading
from src.lex import page, refs, search

SOURCE = {"verse": "Open Scriptures Hebrew Bible", "greek": "MACULA Greek, SBL text", "word": "counted in those texts; Greek partners from MACULA Hebrew", "claim": "book/claims", "link": "computed from shared words"}
MOST = 5  # words in one packet; more would bury the point


def verse(db, ref):
    row = db.execute("SELECT * FROM verse WHERE id = ?", (ref,)).fetchone()
    words = db.execute("SELECT text, after, sound, lemma, gloss FROM word WHERE verse = ? ORDER BY position", (ref,)).fetchall()
    english = dict(db.execute("SELECT plane, text FROM version WHERE verse = ? AND plane IN ('kjv', 'web')", (row["english_id"],)).fetchall())
    greek = row["plane"] == "greek"
    return {"id": f"verse:{ref}", "verse": ref, "title": title(ref), "english": row["english_id"], "language": "G" if greek else "H",
            "words": [[reading(w["text"]), w["after"], w["sound"], w["lemma"], w["gloss"]] for w in words], "versions": english, "source": SOURCE["greek" if greek else "verse"]}


def word(db, code, here=()):
    """A word with its count, its books, what other languages made of it, and where it stands in the verses at hand."""
    body = page.get(db, code[0], int(code[1:]))
    if not body:
        return {"id": f"word:{code}", "language": code[0], "number": int(code[1:]), "word": "", "sound": "", "gloss": "", "count": 0, "books": [], "partners": [], "here": [], "source": SOURCE["word"]}
    books = sorted(((book, len(at)) for book, at in body["uses"].items()), key=lambda b: -b[1])
    partners = [[p["form"], p["sound"], p["percent"]] for p in body["greek"]["partners"] if p["percent"]] if code[0] == "H" else \
        [[h["word"], h["sound"], h["percent"]] for h in body["hebrew"] if h["percent"]]
    return {"id": f"word:{code}", "language": code[0], "number": body["number"], "word": body["word"], "sound": body["sound"], "gloss": body["gloss"], "count": body["count"],
            "books": [[title(b), n] for b, n in books[:4]], "partners": partners[:3], "here": [v for v in here if v.split(".", 1)[1] in body["uses"].get(v.split(".")[0], ())],
            "source": SOURCE["word"]}


def _telling(db, text, verses):
    """The words of these verses worth showing for what was typed: first those whose English was typed, then the rarest."""
    asked, rows = set(tokens(text)), []
    for ref in verses:
        for w in db.execute("SELECT w.gloss, l.language, l.number, l.gloss AS plain, l.count, l.name, l.renderings FROM word w JOIN verse v ON v.id = w.verse "
                            "JOIN lemma l ON l.number = w.lemma AND l.language = CASE v.plane WHEN 'greek' THEN 'G' ELSE 'H' END WHERE w.verse = ?", (ref,)):
            hit = len(asked & set(tokens(f"{w['gloss']} {w['plain']}")))
            rows.append((-hit, w["name"] or w["count"] > 3000, w["count"], f"{w['language']}{w['number']}"))
    return list(dict.fromkeys(code for *_, code in sorted(rows)))[:MOST]


def _near(db, verses, top=4):
    """The nearest verses by shared words, once the link table is filled."""
    marks, out = ",".join("?" * len(verses)), []
    for r in db.execute(f"SELECT * FROM link WHERE plane != 'passage' AND (verse_a IN ({marks}) OR verse_b IN ({marks})) ORDER BY bits DESC, verse_a, verse_b LIMIT ?", (*verses, *verses, 3 * top)):
        pair = (r["verse_a"], r["verse_b"])
        if len(out) < top and pair not in {(x["a"], x["b"]) for x in out}:  # a pair can be joined by its words and by a phrase; the stronger speaks for it
            out.append({"id": f"link:{pair[0]}:{pair[1]}", "a": pair[0], "b": pair[1], "bits": r["bits"], "plane": r["plane"], "language": r["language"], "listed": r["listed"],
                        "shared": json.loads(r["shared"]), "source": SOURCE["link"]})
    return out


def _beside_verses(verses):
    return {"readings": [r for v in verses for r in notes("readings.json", v)], "copies": [r for v in verses for r in notes("manuscripts.json", v)]}


def for_claim(db, number):
    """The whole entry for a checked claim, or None."""
    c = store.get(db, number)
    if not c:
        return None
    others = [r["claim"] for r in db.execute("SELECT DISTINCT b.claim FROM claim_verse a JOIN claim_verse b ON a.verse = b.verse AND a.claim != b.claim WHERE a.claim = ? LIMIT 4", (number,))]
    beside = _beside_verses(c["verses"])
    beside["readings"] = [r for r in beside["readings"] if r["claim"] == c["claim"]]
    return {"state": "checked", "number": number, "section": c["section"], "claim": c["claim"], "verses": [verse(db, v) for v in c["verses"]],
            "words": [word(db, w, c["verses"]) for w in c["words"]], "compare": [word(db, w, c["verses"]) for w in c["compare"]],
            "absent": [dict(word(db, w), id=f"absent:{place}:{w}", inside=title(place)) for place, w in c["absent"]],
            "says": c["says"], "does_not": c["does_not"], "argued": c["argued"], "aloud": c["aloud"], **beside, "links": _near(db, c["verses"]),
            "others": [[n, store.get(db, n)["claim"]] for n in others], "source": SOURCE["claim"]}


def for_text(db, text):
    """The facts about something nobody has checked yet: its verses, their telling words, and the nearest claims that were checked."""
    places = [v for parsed, _, _ in refs.find_all(text) for v in refs.verses(db, parsed)[:3]]
    found = list(dict.fromkeys(places))[:3] or [v["id"] for v in search.verses(db, text, 3)]
    named = [f"{w['language']}{w['number']}" for w in search.words(db, text, 1)] if len(text.split()) < 3 else []
    return about(db, text, found, named, "named" if places else "nearest wording", find(db, text))


def about(db, text, verses, named, how, others):
    """A packet about these verses and words, which somebody else has chosen. how says where the verses came from."""
    codes = list(dict.fromkeys(list(named) + _telling(db, text, verses)))[:MOST]
    return {"state": "not checked", "claim": text, "verses": [verse(db, v) for v in verses], "words": [word(db, c, verses) for c in codes], "compare": [], "absent": [], "how": how,
            **(_beside_verses(verses) if verses else {"readings": [], "copies": []}), "links": _near(db, verses) if verses else [], "others": [[c["number"], c["claim"]] for c in others]}


def facts(packet):
    """Every fact in a packet, for checking that each has an id and a source."""
    return [x for part in ("verses", "words", "compare", "absent", "links") for x in packet[part]]
