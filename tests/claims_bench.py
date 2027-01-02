"""300 questions in words the book never uses. For each answer: is every verse in it real, and is every number in it right?

python3 -m tests.claims_bench prints the questions that were not found. The counts are made again here from the word table, by another road than the pages take.
"""

import collections
import re
from pathlib import Path

from src.claim import find, packet, plain
from src.data.books import by_english, by_osis
from src.data.store import connect

HAND = Path(__file__).parent / "hand" / "questions.txt"
REF = re.compile(r"\b((?:[1-3] )?(?:Song of Solomon|[A-Z][a-z]+)) (\d+):(\d+)")
USED = re.compile(r"^(?:WORD|COMPARE): (\S+(?: \S+)*?) \S+: .*?([\d,]+) uses?\b")


def questions():
    """[(number of the claim, the question)]"""
    rows = [line.split("|", 1) for line in HAND.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [(int(n), text) for n, text in rows]


def real_verse(known, ref):
    """A verse is real when it stands in the original numbering or in the English numbering."""
    try:
        book = by_english(ref[0])
    except (KeyError, ValueError):
        return True  # not a book, such as 'Verse 2:1'
    return book is None or f"{book.osis}.{ref[1]}.{ref[2]}" in known


def run(db):
    """Ask each question twice: as a claim the book knows, and as one it has never seen."""
    known = {x for row in db.execute("SELECT id, english_id FROM verse") for x in row}
    counts = collections.Counter(tuple(r) for r in db.execute("SELECT language, lemma FROM use"))
    books = collections.Counter(tuple(r) for r in db.execute("SELECT language, lemma, substr(verse, 1, instr(verse, '.') - 1) FROM use"))
    out = {"asked": 0, "first": 0, "three": 0, "missed": [], "invented": [], "wrong": []}
    for number, text in questions():
        got = [f["number"] for f in find.find(db, text)]
        out["asked"] += 1
        out["first"] += got[:1] == [number]
        out["three"] += number in got
        if number not in got:
            out["missed"].append((number, text, got))
        for made in ([packet.for_claim(db, got[0])] if got else []) + [packet.for_text(db, text)]:
            said = plain.text(made)
            out["invented"] += [(text, " ".join(r)) for r in REF.findall(said) if not real_verse(known, r)]
            for w in made["words"] + made["compare"]:
                if w["count"] != counts[w["language"], w["number"]]:
                    out["wrong"].append((text, w["id"], w["count"]))
                for name, n in w["books"]:
                    if n != books[w["language"], w["number"], by_english(name).osis]:
                        out["wrong"].append((text, w["id"], name, n))
                if f"{w['count']:,} use" not in said:
                    out["wrong"].append((text, w["id"], "its count is not shown"))
    return out


if __name__ == "__main__":
    found = run(connect(readonly=True))
    print(f"{found['asked']} questions. First: {found['first']}. In the first three: {found['three']}. Verses that do not exist: {len(found['invented'])}. Wrong numbers: {len(found['wrong'])}.")
    for row in found["missed"] + found["invented"][:20] + found["wrong"][:20]:
        print(row)
