"""One record for each word, made once when the book is built. The phone, the public site and the printed book all show this record."""

import collections
import json
import re
from pathlib import Path

from src.data.books import title
from src.data.clean import reading
from src.data.load_lexicon import king_james
from src.lex import forms, twins
from src.lex.company import company
from src.lex.example import example, needs
from src.lex.partner import Partners, plain
from src.lex.roots import root
from src.lex.sound import say
from src.lex.words import HAND, Words

NOTES = Path(__file__).with_name("notes.json")


def short_gloss(words, partners, n):
    """One short English label: the hand-written one, else the commonest study gloss, else the old dictionary's."""
    if n in HAND:
        return HAND[n]
    if words.lemma[n]["name"]:
        written = collections.Counter(e for p in words.pieces[n] if (e := plain(p.gloss, keep=True)))
        if written:
            return written.most_common(1)[0][0]
    found = partners.english(n, 1)
    if found:
        return re.sub("^(than|o|so|more) ", "", found[0][0])
    row = words.lemma[n]
    return (king_james(row["renderings"]) or [row["gloss"]])[0] or "no one-word gloss"


def by_book(verses):
    """{book: ['3.16', ...]}: every use, with its place."""
    out = collections.defaultdict(list)
    for verse in verses:
        book, _, rest = verse.partition(".")
        out[book].append(rest)
    return dict(out)


def _example(words, n):
    verse = example(words, n)
    if not verse:
        return None
    rows = words.db.execute("SELECT position, text, after, sound FROM word WHERE verse = ? ORDER BY position", (verse,)).fetchall()
    english, text = words.db.execute("SELECT english_id, text FROM verse LEFT JOIN version ON version.plane = 'kjv' AND version.verse = english_id "
                                     "WHERE id = ?", (verse,)).fetchone()
    return {"verse": verse, "words": [[reading(r["text"]), r["after"], r["sound"]] for r in rows], "here": [u.position for u in words.uses[n] if u.verse == verse],
            "english": english, "kjv": text}


def hebrew_page(words, partners, ends, notes, n):
    """Everything known about one Hebrew or Aramaic word. Keys never change; a part with nothing to show is empty, not missing."""
    row, uses = words.lemma[n], words.uses[n]
    spellings, ranked = words.spellings(n), n in words.rank
    greek = partners.greek(n)
    for p in greek["partners"]:
        p["sound"] = words.greek[p["number"]]["sound"] if p["number"] in words.greek else ""
        p["also"] = [dict(words.tag(h["number"]), percent=h["percent"]) for h in partners.hebrew(p["number"], 4) if h["number"] != n and h["percent"] >= 5][:2]
    verse = _example(words, n) if ranked else None
    need, later = needs(words, n, verse["verse"]) if verse else ([], [])
    return {
        "language": "H", "number": n, "word": row["form"], "sound": say(row["form"]), "gloss": row["gloss"], "count": len(uses), "rank": row["rank"],
        "share": round(100 * row["share"], 1) if row["share"] else None, "name": bool(row["name"]), "kinds": forms.kinds(uses),
        "aramaic": sum(u.tongue == "A" for u in uses), "uses": by_book(u.verse for u in uses), "stems": forms.stems(uses), "shapes": forms.shapes(uses)[:4],
        "spellings": len({f for f, _ in spellings}), "written": [[f, s, c] for (f, s), c in spellings.most_common(4)], "forms": forms.table(uses, ends)[:60],
        "english": partners.english(n), "king_james": king_james(row["renderings"])[:8], "greek": greek,
        "same_letters": [words.tag(x) for x in twins.same_letters(words, n)] if ranked else [],
        "look_alikes": [words.tag(x) for x in twins.look_alikes(words, n)] if ranked else [],
        "company": [dict(words.tag(x), verses=k) for x, k in company(words, n)] if ranked else [],
        "example": verse, "needs": [words.tag(x) for x in need], "later": [words.tag(x) for x in later], "note": notes.get(f"H{n}"), "root": root(words, n)}


def greek_page(words, partners, glosses, notes, n):
    """A Greek word is shown as evidence: its uses, its glosses, and the Hebrew words it had to stand for."""
    row = words.greek[n]
    return {"language": "G", "number": n, "word": row["form"], "sound": row["sound"], "gloss": row["gloss"], "count": row["count"],
            "uses": by_book(words.greek_uses[n]), "note": notes.get(f"G{n}"), "glosses": [[g, c] for g, c in glosses[n].most_common(6)],
            "hebrew": [dict(words.tag(h["number"]), times=h["times"], percent=h["percent"]) for h in partners.hebrew(n)]}


def study_glosses(db):
    out = collections.defaultdict(collections.Counter)
    for n, gloss in db.execute("SELECT lemma, gloss FROM word w JOIN verse v ON v.id = w.verse WHERE plane = 'greek' AND lemma IS NOT NULL ORDER BY place, position"):
        if line := re.sub(r"[\[\]\-.]", "", gloss).strip():
            out[n][line] += 1
    return out


def build(db):
    """Glosses and sounds into the word list, then every page into its table. Returns how many pages."""
    words = Words(db)
    partners = Partners(words)
    db.executemany("UPDATE lemma SET sound = ?, gloss = ? WHERE language = 'H' AND number = ?",
                   [(say(row["form"]), short_gloss(words, partners, n), n) for n, row in words.lemma.items()])
    words.lemma = {row["number"]: row for row in db.execute("SELECT * FROM lemma WHERE language = 'H'")}
    notes = json.loads(NOTES.read_text(encoding="utf-8"))
    ends = {tuple(r) for r in db.execute("SELECT verse, position, part FROM (SELECT verse, position, part, max(part) OVER (PARTITION BY verse, position) last "
                                         "FROM use WHERE language = 'H') WHERE part < last")} | _suffixed(db)
    glosses = study_glosses(db)
    rows = [("H", n, hebrew_page(words, partners, ends, notes, n)) for n in words.uses if n in words.lemma]
    rows += [("G", n, greek_page(words, partners, glosses, notes, n)) for n in words.greek]
    said = _claims(db)
    rows = [(a, n, body | {"claims": said.get(f"{a}{n}", [])}) for a, n, body in rows]
    db.executemany("INSERT INTO page VALUES (?, ?, ?)", ((a, n, json.dumps(body, ensure_ascii=False, separators=(",", ":"))) for a, n, body in rows))
    return len(rows)


def _claims(db):
    """'H6763' -> [[number, claim]]: the claims that stand on a word."""
    out = collections.defaultdict(list)
    for r in db.execute("SELECT DISTINCT w.word, c.number, c.claim FROM claim_word w JOIN claim c ON c.number = w.claim WHERE role = 'word' ORDER BY c.number"):
        out[r["word"]].append([r["number"], r["claim"]])
    return out


def _suffixed(db):
    """Pieces with an ending such as 'his' after them: the grammar code goes on past their own part."""
    return {tuple(r) for r in db.execute("SELECT u.verse, u.position, u.part FROM use u JOIN word w ON w.verse = u.verse AND w.position = u.position "
                                         "WHERE language = 'H' AND length(w.grammar) - length(replace(w.grammar, '/', '')) >= u.part")}


def get(db, language, number):
    """The record of one word, or None."""
    row = db.execute("SELECT body FROM page WHERE language = ? AND number = ?", (language, number)).fetchone()
    return json.loads(row["body"]) if row else None


def as_printed(body):
    """The lines of the printed book for the same word, to prove that book and app agree."""
    tag = lambda t: f"{t['word']} {t['sound']} ({t['gloss']})"  # noqa: E731
    out = [f"ENTRY: H{body['number']}; {', '.join(body['kinds'])}; {body['count']:,} uses; the words up to here cover {body['share']:.1f}% of the text",
           "WHERE: " + ", ".join(f"{title(b)} {c}" for b, c in collections.Counter({b: len(v) for b, v in body["uses"].items()}).most_common(5))]
    if body["stems"]:
        out.append("STEMS: " + ", ".join(f"{a} {c:,}" for a, c in body["stems"][:5]) + ". SHAPES: " + ", ".join(f"{a} {c:,}" for a, c in body["shapes"]))
    if body["same_letters"]:
        out.append("SAME LETTERS: " + ", ".join(map(tag, body["same_letters"])))
    if body["look_alikes"]:
        out.append("LOOKS LIKE: " + ", ".join(map(tag, body["look_alikes"])))
    if body["company"]:
        out.append("KEEPS COMPANY WITH: " + ", ".join(f"{tag(t)} {t['verses']}" for t in body["company"]))
    if len(body["english"]) > 1:
        out.append("ENGLISH: " + ", ".join(f"{e} {p}%" for e, _, p in body["english"] if p))
    if body["king_james"]:
        out.append("KING JAMES: " + ", ".join(body["king_james"]))
    greek = [f"{p['form']} {p['percent']}%" + (f" (also stands for {', '.join(f'''{a['word']} {a['percent']}%''' for a in p['also'])})" if p["also"] else "")
             for p in body["greek"]["partners"] if p["percent"]]
    if body["greek"]["other"]["percent"] >= 10:
        greek.append(f"{body['greek']['other']['percent']}% other words such as {' and '.join(body['greek']['other']['forms'])}")
    return out + (["GREEK: " + "; ".join(greek)] if greek else [])
