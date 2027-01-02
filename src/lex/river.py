"""One word splits into many, and many join into one: each use followed from the Hebrew through the old Greek into English."""

import collections

from src.data.clean import greek_letters
from src.lex.partner import SMALL_GREEK, SMALL_OK, plain

C = collections.Counter
LEAST = .03  # a stream thinner than this is joined with the other thin ones, and the page says how many they are
OTHERS, NONE = "others", "none"


def _streams(found, total):
    """key -> the stream it runs in: its own, or the one for all that are thin"""
    return {key: key if n >= LEAST * total or key == NONE else OTHERS for key, n in found.items()}


def _banks(found, run, tell):
    """The streams of one column, widest first, with the joined one and the empty one last."""
    wide = C()
    for key, n in found.items():
        wide[run[key]] += n
    order = sorted(wide, key=lambda k: (k == NONE, k == OTHERS, -wide[k], str(k)))
    return [{"key": str(k), "n": wide[k], **({"joined": sum(r == OTHERS for r in run.values())} if k == OTHERS else {} if k == NONE else tell(k))} for k in order]


def _flows(pairs, left, right):
    """[[place in the left column, place in the right column, how many]]"""
    a, b = ({row["key"]: i for i, row in enumerate(column)} for column in (left, right))
    return sorted([a[str(x)], b[str(y)], n] for (x, y), n in pairs.items())


def _join(pairs, first, second):
    out = C()
    for (x, y), n in pairs.items():
        out[first.get(x, x), second.get(y, y)] += n
    return out


def rows(body):
    """The streams as plain lines, one list for each pair of columns: [[[from, to, uses]]]"""
    name = lambda row: row.get("text") or row.get("sound") or ("others" if row["key"] == "others" else "no word")  # noqa: E731
    return [[[name(body["columns"][k][a]), name(body["columns"][k + 1][b]), f"{n:,}"] for a, b, n in flows] for k, flows in enumerate(body["flows"])]


def river(db, codes):
    """{columns: [Hebrew, Greek, English], flows: [Hebrew to Greek, Greek to English], uses}, or None when there is nothing to follow.

    Hebrew words are followed use by use. A Greek word gathers the Hebrew words it stood for in the old Greek Bible, and is then followed into English in the New Testament,
    so its two halves are counted in two different books.
    """
    def tell(language):
        def one(number):
            r = db.execute("SELECT form, sound, gloss FROM lemma WHERE language = ? AND number = ?", (language, number)).fetchone()
            return {"word": f"{language}{number}", "form": r["form"], "sound": r["sound"], "gloss": r["gloss"]}
        return one
    known = lambda language: {r[0] for r in db.execute("SELECT number FROM lemma WHERE language = ? AND form IS NOT NULL", (language,))}  # noqa: E731  (a few numbers in the sources stand in no dictionary)
    say = lambda gloss: {"text": gloss}  # noqa: E731
    numbers = [int(c[1:]) for c in codes]
    marks = ",".join("?" * len(numbers))
    if codes[0][0] == "H":
        rows = db.execute(f"SELECT lemma, greek_lemma, greek, gloss FROM piece WHERE lemma IN ({marks})", numbers).fetchall()
        if not rows:
            return None
        greeks = known("G")
        held = [(r["lemma"], r["greek_lemma"] if r["greek_lemma"] in greeks and (r["greek_lemma"] not in SMALL_GREEK or r["lemma"] in SMALL_OK) else OTHERS if greek_letters(r["greek"]) else NONE, plain(r["gloss"]) or NONE) for r in rows]
        found = [C(h[k] for h in held) for k in range(3)]
        runs = [{k: k for k in found[0]}, *(_streams(f, len(held)) for f in found[1:])]
        columns = [_banks(f, run, t) for f, run, t in zip(found, runs, (tell("H"), tell("G"), say))]
        return {"columns": columns, "flows": [_flows(_join(C((h[k], h[k + 1]) for h in held), runs[k], runs[k + 1]), columns[k], columns[k + 1]) for k in (0, 1)], "uses": len(held)}
    number = numbers[0]
    if number not in known("G"):
        return None
    hebrews, left = known("H"), C()
    for lemma, n in db.execute("SELECT lemma, count(*) FROM piece WHERE greek_lemma = ? AND lemma IS NOT NULL GROUP BY lemma", (number,)):
        left[lemma if lemma in hebrews else NONE] += n
    right = C()
    for gloss, n in db.execute("SELECT w.gloss, count(*) FROM word w JOIN verse v ON v.id = w.verse WHERE w.lemma = ? AND v.plane = 'greek' GROUP BY w.gloss", (number,)):
        right[plain(gloss) or NONE] += n
    if not left and not right:
        return None
    runs = [_streams(f, f.total()) for f in (left, right)]
    first, last, middle = _banks(left, runs[0], tell("H")), _banks(right, runs[1], say), [{"key": str(number), "n": max(left.total(), right.total()), **tell("G")(number)}]
    return {"columns": [first, middle, last], "flows": [[[i, 0, row["n"]] for i, row in enumerate(first)], [[0, i, row["n"]] for i, row in enumerate(last)]], "uses": right.total()}
