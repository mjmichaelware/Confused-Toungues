"""Prove a claim against the text: its verses are real, its words are in them, and what it calls absent is absent."""

from src.claim.read import missing


def verses_exist(db, claim):
    return [f"{claim['at']}: there is no verse {v}" for v in claim["verses"] if not db.execute("SELECT 1 FROM verse WHERE id = ?", (v,)).fetchone()]


def witness(db, claim):
    """A word the claim stands on must be in at least one verse it names."""
    out, marks = [], ",".join("?" * len(claim["verses"]))
    for code in claim["words"]:
        if not db.execute(f"SELECT 1 FROM use WHERE language = ? AND lemma = ? AND verse IN ({marks})", (code[0], int(code[1:]), *claim["verses"])).fetchone():
            out.append(f"{claim['at']}: {code} is in none of {' '.join(claim['verses'])}")
    return out


def absence(db, claim):
    """A word called absent is looked for through the whole place, a book or a chapter or a verse."""
    out = []
    for place, code in claim["absent"]:
        hits = [r["verse"] for r in db.execute("SELECT DISTINCT verse FROM use JOIN verse v ON v.id = verse WHERE language = ? AND lemma = ? AND (verse = ? OR verse LIKE ?) ORDER BY v.place",
                                               (code[0], int(code[1:]), place, place + ".%"))]
        if hits:
            out.append(f"{claim['at']}: {code} is not absent from {place}. It is in {', '.join(hits[:3])}")
    return out


def relatives(db, code):
    """Other numbers spelled with the same letters or built on the same root. A person must look at these, since absence of one number is not absence of an idea."""
    row = db.execute("SELECT form, root FROM lemma WHERE language = ? AND number = ?", (code[0], int(code[1:]))).fetchone()
    if not row:
        return []
    found = db.execute("SELECT number FROM lemma WHERE language = ? AND number != ? AND count > 0 AND (root = ? OR number = ? OR root = ?)",
                       (code[0], int(code[1:]), int(code[1:]), row["root"] or -1, row["root"] or -1))
    return [f"{code[0]}{r['number']}" for r in found]


def problems(db, claims):
    """Every fault in a list of claims, in words. An empty list means every one is proved."""
    out, seen = [], {}
    for claim in claims:
        out += [f"{claim['at']}: {name} is missing" for name in missing(claim)]
        out += verses_exist(db, claim) + witness(db, claim) + absence(db, claim)
        if claim["claim"] in seen:
            out.append(f"{claim['at']}: says the same as {seen[claim['claim']]}")
        seen[claim["claim"]] = claim["at"]
    return out
