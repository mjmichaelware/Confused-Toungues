"""Every use of a word, in Bible order, by form, or by who does it. To know a word, see every place it stands."""

import collections
import json
import re

from src.data.books import title
from src.data.clean import greek_letters, letters, reading
from src.data.grammar import decode
from src.lex.partner import plain

PAGE = 100  # rows sent at a time; the longest list has eleven thousand
AROUND = 6  # words shown on each side of a use in a long verse
ORDERS = ("book", "form", "doer")
SILENT = "the source does not say"  # a verb whose doer MACULA leaves out


def _form(row, code):
    """What to sort a use under: 'qal perfect' for a verb, the written form without its vowels for any other word."""
    if code[0] == "G":
        return greek_letters(row["text"])
    part = decode(row["tag"], row["tongue"])
    return f"{part['stem']} {part['form']}" if part["kind"] == "verb" else letters(row["text"])


def doers(db, where, given):
    """(verse, place of the written word) -> who does it there, as [number, gloss] pairs, for the verbs of one word or of one verse. Only where the source names someone."""
    out = collections.defaultdict(list)
    for r in db.execute("SELECT p.verse, p.position, w.lemma, w.gloss FROM piece p JOIN doer d ON d.verse = p.verse AND d.part = p.part JOIN piece w ON w.verse = d.who_verse AND w.part = d.who_part "
                        f"WHERE {where} AND p.kind = 'verb' ORDER BY p.verse, p.part, d.place", (given,)):
        out[r["verse"], r["position"]].append([r["lemma"], re.sub("^O ", "", plain(r["gloss"], keep=True)) or re.sub(r"[][()?]", "", r["gloss"]).strip()])
    return out


def every(db, code):
    """[{verse, at, text, form, doer}] in Bible order: one row for each use, as many as the count on the word's own page."""
    rows = db.execute("SELECT u.verse, u.position, u.text, u.tag, u.tongue FROM use u JOIN verse v ON v.id = u.verse WHERE u.language = ? AND u.lemma = ? ORDER BY v.place, u.position, u.part", (code[0], int(code[1:]))).fetchall()
    who = doers(db, "p.lemma = ?", int(code[1:])) if code[0] == "H" else {}
    verb = code[0] == "H" and any(r["tag"][:1] == "V" for r in rows)
    return [{"verse": r["verse"], "at": r["position"], "text": reading(r["text"]), "form": _form(r, code),
             "doer": ((", ".join(dict.fromkeys(name for _, name in who[r["verse"], r["position"]] if name)) or SILENT) if (r["verse"], r["position"]) in who else SILENT) if verb else ""} for r in rows]


def _around(line, at):
    """The words near a use, how many of them come before it, and whether the verse goes on at either end."""
    first, last = max(0, at - 1 - AROUND), at + AROUND
    return {"words": [[text, after] for text, after, _ in line[first:last]], "lit": at - 1 - first, "cut": [first > 0, last < len(line)]}


def lined(db, rows):
    """Uses with the line each stands in and what it means there"""
    lines = collections.defaultdict(list)
    for w in db.execute("SELECT verse, text, after, gloss FROM word WHERE verse IN (SELECT value FROM json_each(?)) ORDER BY verse, position", (json.dumps(sorted({r["verse"] for r in rows})),)):
        lines[w["verse"]].append((reading(w["text"]), w["after"], w["gloss"]))
    return [{"verse": r["verse"], "title": title(r["verse"]), "at": r["at"], "gloss": lines[r["verse"]][r["at"] - 1][2], **_around(lines[r["verse"]], r["at"])} for r in rows]


def page(db, code, order="book", start=0):
    """A hundred rows from a place in the list, with the line each use stands in, and the sizes of the groups they fall into. None when the word is not used."""
    rows = every(db, code)
    if not rows or order not in ORDERS or not 0 <= start < len(rows):
        return None
    verb = bool(rows[0]["doer"])
    group = {"book": lambda r: r["verse"].split(".")[0], "form": lambda r: r["form"], "doer": lambda r: r["doer"]}[order]
    sizes = collections.Counter(map(group, rows))
    if order != "book":
        last = {SILENT: 1}
        rows.sort(key=lambda r: (last.get(group(r), 0), -sizes[group(r)], group(r)))  # steady, so Bible order holds inside a group
    shown = rows[start:start + PAGE]
    row = db.execute("SELECT form, sound, gloss, count FROM lemma WHERE language = ? AND number = ?", (code[0], int(code[1:]))).fetchone()
    return {"word": code, "form": row["form"], "sound": row["sound"], "gloss": row["gloss"], "count": len(rows), "order": order, "start": start,
            "orders": ["book", "form", "doer"] if verb else ["book", "form"], "silent": sum(r["doer"] == SILENT for r in rows) if verb else 0,
            "groups": [[name, n] for name, n in sorted(sizes.items(), key=lambda x: (x[0] == SILENT, -x[1], x[0]))] if order != "book" else [[title(b), n] for b, n in sizes.items()],
            "rows": [with_line | {"group": title(group(r)) if order == "book" else group(r)} for r, with_line in zip(shown, lined(db, shown))]}
