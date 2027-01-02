"""One finished record for each lesson, made once when the book is built. Nothing unproved gets in."""

import json
import re
from pathlib import Path

from src.claim import fill, packet
from src.data.books import title
from src.data.clean import reading
from src.data.grammar import HEBREW_STEM
from src.learn import lessons
from src.lex.words import Words

BOOK = Path(__file__).resolve().parents[2] / "book"
LETTERS = json.loads((Path(__file__).resolve().parents[1] / "lex" / "letters.json").read_text(encoding="utf-8"))
SPOT = re.compile(r"\{([^{}]+)\}")
# What the hand or the eye does after reading a lesson. draw: letters to trace. sort: two letters told apart in real words.
# verse: read it to the rest, and on. Any lesson with pairs of its own offers those too.
PRACTICE = {
    1: [["draw", "אמל"]], 2: [["draw", "אבמלשם"]], 3: [["sort", "דר"], ["sort", "הח"], ["sort", "בכ"], ["sort", "גנ"], ["sort", "וז"], ["draw", "דרהחבכוזגני"]],
    4: [["draw", "טסעפצקרת"], ["sort", "סם"], ["sort", "שת"]], 5: [["draw", "ךםןףץ"]], 10: [["verse", "Gen.1.1"]], 11: [["bare", "Gen.1.1"], ["bare", "Gen.1.2"], ["bare", "Gen.1.3"]],
    27: [["verse", "Gen.4.8"]], 40: [["verse", "Gen.1.3"], ["verse", "Gen.1.4"], ["verse", "Gen.1.5"]], 41: [["front", "Gen.4.1"], ["front", "Gen.4.4"]],
    45: [["verse", "Gen.1.1"], ["verse", "Isa.40.3"]], 48: [["verse", "Gen.9.6"]], 51: [["verb", "Ruth.1.16"], ["verb", "Ps.23.1"]], 53: [["claims", ""]],
}


class Unproved(Exception):
    """A lesson failed a check."""


def _letters(db):
    """The alphabet: letter, name, sound now and long ago, number, how often it is written."""
    count = dict.fromkeys("אבגדהוזחטיךכלםמןנסעףפץצקרשת", 0)
    for (text,) in db.execute("SELECT bare FROM word w JOIN verse v ON v.id = w.verse WHERE plane != 'greek'"):
        for ch in text:
            count[ch] += 1
    end = {"כ": "ך", "מ": "ם", "נ": "ן", "פ": "ף", "צ": "ץ"}
    return [["Letter", "Name", "Sound", "Counts as", "Written"]] + [
        [x["shape"] + (" " + end[x["shape"]] if x["shape"] in end else ""), x["name"], x["sound"] + (f"; long ago {x['once']}" if x["once"] else ""), str(x["value"]), f"{count[x['shape']] + count.get(end.get(x['shape']), 0):,}"]
        for x in LETTERS if not x["final"]]


def _stems(db):
    rows = db.execute("SELECT substr(tag, 2, 1) AS stem, count(*) AS n FROM use WHERE language = 'H' AND tongue = 'H' AND tag LIKE 'V%' GROUP BY stem ORDER BY n DESC LIMIT 7")
    return ", ".join(f"{HEBREW_STEM[r['stem']]} {r['n']:,}" for r in rows)


def _verbs(db, words):
    """The ten commonest verbs with their story form."""
    out = [["Verb", "Means", "Uses", "Story form: and he"]]
    for n in words.order[:200]:
        tags = [u.tag for u in words.uses[n]]
        if sum(t[:1] == "V" for t in tags) * 2 > len(tags):
            story = db.execute("SELECT text, sound, count(*) AS n FROM word WHERE lemma = ? AND grammar LIKE 'HC/V_w3ms' GROUP BY text, sound ORDER BY n DESC LIMIT 1", (n,)).fetchone()
            row = words.lemma[n]
            out.append([f"{row['form']} {row['sound']}", row["gloss"], f"{row['count']:,}", f"{reading(story['text'])} {story['sound']}"])
            if len(out) == 11:
                return out


class Filler:
    """Turns {...} in a lesson into pieces: text, a form with its sound, or a verse. Keeps what could not be proved."""

    def __init__(self, db):
        self.db, self.words, self.bad = db, Words(db), []
        self.held = {"m": json.loads((BOOK / "measured.json").read_text()), "l": json.loads((BOOK / "measured_links.json").read_text())}

    def measured(self, kind, path):
        at = self.held[kind]
        for key in path.split("."):
            at = at[int(key)] if isinstance(at, list) else at[key]
        return at

    def one(self, spot, where):
        if spot == "stems":
            return _stems(self.db)
        if re.fullmatch(r"[HG]\d+", spot):
            return f"{fill.count(self.db, [spot]):,}"
        kind, _, rest = spot.partition(":")
        if kind == "f":
            found = lessons.written().get(reading(rest))
            if not found:
                self.bad.append(f"{where}: {rest} is not written in the Hebrew Bible")
                return rest
            return ["form", reading(rest), found.sound, found.number]
        if kind == "v":
            if not self.db.execute("SELECT 1 FROM verse WHERE id = ?", (rest,)).fetchone():
                self.bad.append(f"{where}: there is no verse {rest}")
            return ["verse", rest]
        if kind == "pct":
            return f"{100 * self.measured('m', rest):.0f}%"
        if kind == "stem":
            counts = dict(map(tuple, self.measured("m", "stems")))
            return f"{100 * counts[rest] / sum(counts.values()):.0f}%"
        value = self.measured(kind, rest)
        return f"{value:,}" if isinstance(value, (int, float)) else str(value)

    def pieces(self, line, where):
        out, at = [], 0
        for spot in SPOT.finditer(line):
            out += [line[at:spot.start()], self.one(spot[1], where)]
            at = spot.end()
        joined = []
        for piece in [*out, line[at:]]:
            if isinstance(piece, str) and joined and isinstance(joined[-1], str):
                joined[-1] += piece
            elif piece:
                joined.append(piece)
        return joined


def _sentence(pieces):
    """The book prints short lines. On a page each begins and ends like a sentence."""
    if len(pieces) == 1 and not isinstance(pieces[0], str):
        return pieces
    if isinstance(pieces[0], str):
        pieces[0] = pieces[0][:1].upper() + pieces[0][1:]
    if isinstance(pieces[-1], str) and pieces[-1][-1:] in ".?!:":
        return pieces
    return [*pieces[:-1], pieces[-1] + "."] if isinstance(pieces[-1], str) else [*pieces, "."]


def _lines(lesson, filler):
    """[[head, pieces]] with each table gathered as ["", [["table", rows]]]."""
    out, where = [], f"lesson {lesson['number']}"
    for head, line in lesson["lines"]:
        table = {"{letters}": lambda: _letters(filler.db), "{topverbs}": lambda: _verbs(filler.db, filler.words)}.get(line)
        if table:
            out.append(["", [["table", table()]]])
        elif line.startswith("|"):
            row = [cell.strip() for cell in line.strip("| ").split("|")]
            if out and out[-1][1][0][0] == "table":
                out[-1][1][0][1].append(row)
            else:
                out.append(["", [["table", [row]]]])
        else:
            out.append([head, _sentence(filler.pieces(line, where))])
    return out


def _words(db, lines):
    """The words a lesson brings, in order: forms shown, and every word of a verse read whole in lesson ten."""
    numbers = [p[3] for _, pieces in lines for p in pieces if p[0] == "form" and p[3]]
    numbers += [n for head, pieces in lines if head == "READ" for p in pieces if p[0] == "verse" for (n,) in db.execute("SELECT lemma FROM word WHERE verse = ? AND lemma IS NOT NULL ORDER BY position", (p[1],))]
    return list(dict.fromkeys(numbers))


def build(db, every=None):
    """Replace all lessons. Returns how many."""
    every = lessons.lessons() if every is None else every
    order, filler, by = lessons.order(every), Filler(db), {x["number"]: x for x in every}
    lines = {n: _lines(by[n], filler) for n in order}
    wrong = [f"lesson {x['number']} lacks {name}" for x in every for name in lessons.missing(x)] + filler.bad
    if wrong:
        raise Unproved("\n".join(wrong))
    rows = []
    for place, n in enumerate(order):
        x = by[n]
        refs = dict.fromkeys(p[1] for _, pieces in lines[n] for p in pieces if p[0] == "verse")
        body = {"number": n, "section": x["section"], "title": x["title"], "needs": [[m, by[m]["title"]] for m in x["needs"]], "lines": lines[n],
                "verses": {ref: packet.verse(db, ref) for ref in refs}, "words": _words(db, lines[n]),
                "pairs": [r["key"] for r in db.execute("SELECT key FROM contrast WHERE lesson = ? ORDER BY place LIMIT 12", (n,))],
                "practice": [[kind, what, title(what) if "." in what else ""] for kind, what in PRACTICE.get(n, ())],
                "before": order[place - 1] if place else None, "after": order[place + 1] if place + 1 < len(order) else None}
        rows.append((n, x["section"], x["title"], json.dumps(body, ensure_ascii=False, separators=(",", ":"))))
    db.executemany("INSERT INTO lesson VALUES (?, ?, ?, ?)", rows)
    return len(rows)


def get(db, number):
    row = db.execute("SELECT body FROM lesson WHERE number = ?", (number,)).fetchone()
    return json.loads(row["body"]) if row else None


def listing(db):
    """[[section, [[number, title]]]]"""
    out = {}
    for r in db.execute("SELECT number, section, title FROM lesson ORDER BY number"):
        out.setdefault(r["section"], []).append([r["number"], r["title"]])
    return [[name, rows] for name, rows in out.items()]
