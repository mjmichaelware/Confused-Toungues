"""One shape for a verse, whatever asks for it: its words in reading order, its marks, and the English beside it."""

import functools

from src.claim.beside import notes
from src.data import greek_form
from src.data.books import title
from src.data.clean import reading
from src.data.grammar import phrase, plainly
from src.read import lines, margin, marks, versions

COLUMNS = "verse, position, text, after, sound, lemma, gloss, grammar, greek_lemma"


@functools.cache
def grammar(plane, code):
    """[names, plain words]: 'HC/Vqw3ms' -> ['conjunction + verb, qal sequential imperfect, ...', 'He or it. The next step of a story.']"""
    if plane == "greek":
        return [greek_form.phrase(code), ""]
    tags = [tag for tag in code[1:].split("/") if tag]
    return [" + ".join(phrase(tag, code[:1]) for tag in tags), " ".join(x for x in (plainly(tag, code[:1]) for tag in tags) if x)]


def words(rows):
    """[text, after, sound, its number, gloss] for each written word."""
    return [[reading(w["text"]), w["after"], w["sound"], w["lemma"], w["gloss"]] for w in rows]


def record(row, rows, read, codes, titles, said=(), english=()):
    """A verse from its row, its word rows and its rows from the margin. codes collects each grammar code once; a word keeps its place in that list."""
    ref = row["id"]
    out = {"id": ref, "english": row["english_id"], "plane": row["plane"], "words": [[*w, codes.setdefault((row["plane"], r["grammar"]), len(codes))] for w, r in zip(words(rows), rows)],
           "versions": dict(english), **lines.rests(ref, rows, row["plane"])}
    extra = {"margin": marks.margin(read), "aramaic": marks.aramaic(row["plane"], rows), "gaps": marks.gaps(rows), "number": marks.numbers(ref, row["english_id"], ref in titles),
             "mark": row["mark"], "claims": list(said), "copies": notes("manuscripts.json", ref)}
    return out | {name: value for name, value in extra.items() if value}


def verse(db, ref):
    """Everything about one verse, in one call; None when there is no such verse."""
    row = db.execute("SELECT * FROM verse WHERE id = ?", (ref,)).fetchone()
    if not row:
        return None
    rows = db.execute(f"SELECT {COLUMNS} FROM word WHERE verse = ? ORDER BY position", (ref,)).fetchall()
    read = db.execute("SELECT * FROM margin WHERE verse = ? ORDER BY position", (ref,)).fetchall()
    said = [[r["number"], r["claim"]] for r in db.execute("SELECT number, c.claim FROM claim_verse v JOIN claim c ON c.number = v.claim WHERE verse = ? ORDER BY place, number", (ref,))]
    codes, near = {}, [db.execute("SELECT id FROM verse WHERE place = ?", (row["place"] + step,)).fetchone() for step in (-1, 1)]
    body = record(row, rows, read, codes, marks.titles(db, row["chapter"]) if row["book"] == "Ps" else (), said)
    return body | {"name": title(ref), "grammar": [grammar(*c) for c in codes], "versions": versions.beside(db, row["english_id"]), "greek": versions.greek(db, ref, row["plane"]), **margin.ties(db, ref), "before": near[0] and near[0]["id"], "after": near[1] and near[1]["id"]}
