"""One record for each chapter: every verse with its words, its margin readings and the English beside it."""

from src.claim.beside import notes
from src.data.books import all_books, by_osis, title
from src.data.clean import reading
from src.data.grammar import phrase


def books(db):
    """[[book, English name, plane, [verses in each chapter]]] in Bible order, in the numbers of the original text."""
    rows = db.execute("SELECT book, chapter, count(*) AS verses, min(plane) AS plane FROM verse GROUP BY book, chapter ORDER BY min(place)").fetchall()
    size, plane = {}, {}
    for row in rows:
        size.setdefault(row["book"], []).append(row["verses"])
        plane.setdefault(row["book"], "greek" if row["plane"] == "greek" else "hebrew")
    return [[b.osis, b.english, plane[b.osis], size[b.osis]] for b in all_books() if b.osis in size]


def _grammar(code):
    """'HC/R/Ncbsc' -> 'joining word + preposition + noun, ...'. Greek codes are left as they are."""
    if code[:1] not in "HA" or "-" in code or len(code) < 2:
        return code
    return " + ".join(phrase(tag, code[0]) for tag in code[1:].split("/") if tag)


def chapter(db, book, number):
    """None when there is no such chapter. A word is [text, after, sound, its number, gloss, place in the grammar list]."""
    verses = db.execute("SELECT * FROM verse WHERE book = ? AND chapter = ? ORDER BY place", (book, number)).fetchall()
    if not verses:
        return None
    ends = (verses[0]["place"] - 1, verses[-1]["place"] + 1)
    around = [db.execute("SELECT book || '.' || chapter AS at FROM verse WHERE place = ?", (p,)).fetchone() for p in ends]
    english = {code: dict(db.execute("SELECT verse, text FROM version WHERE plane = ? AND verse IN (SELECT english_id FROM verse WHERE book = ? AND chapter = ?)",
                                     (code, book, number)).fetchall()) for code in ("kjv", "web", "bsb")}
    said = {}
    for r in db.execute("SELECT v.verse, c.number, c.claim FROM claim_verse v JOIN claim c ON c.number = v.claim WHERE v.verse LIKE ? ORDER BY v.place, c.number", (f"{book}.{number}.%",)):
        said.setdefault(r["verse"], []).append([r["number"], r["claim"]])
    grammar, out = {}, []
    for verse in verses:
        words = [[reading(w["text"]), w["after"], w["sound"], w["lemma"], w["gloss"], grammar.setdefault(w["grammar"], len(grammar))]
                 for w in db.execute("SELECT * FROM word WHERE verse = ? ORDER BY position", (verse["id"],))]
        row = {"id": verse["id"], "english": verse["english_id"], "plane": verse["plane"], "words": words,
               "versions": {code: lines[verse["english_id"]] for code, lines in english.items() if verse["english_id"] in lines}}
        margin = [[m["position"], m["written"], reading(m["read"])] for m in db.execute("SELECT * FROM margin WHERE verse = ? ORDER BY position", (verse["id"],))]
        out.append(row | ({"margin": margin} if margin else {}) | ({"mark": verse["mark"]} if verse["mark"] else {})
                   | ({"claims": said[verse["id"]]} if verse["id"] in said else {}) | ({"copies": found} if (found := notes("manuscripts.json", verse["id"])) else {}))
    return {"book": book, "chapter": number, "title": f"{by_osis(book).english} {number}", "before": around[0] and around[0]["at"], "after": around[1] and around[1]["at"],
            "grammar": [_grammar(code) for code in grammar], "verses": out}


def plain(record, verse=None):
    """The same record as lines of text, for a browser with scripts off and for the command line."""
    for row in record["verses"]:
        if verse in (None, row["id"]):
            yield title(row["id"]), "".join(w[0] + w[1] for w in row["words"]).strip(), " ".join(w[2] for w in row["words"]), row["versions"].get("kjv", "")
