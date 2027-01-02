"""Telling two letters apart: the same word but for one letter, and both words really in the Bible."""

import collections

from src.data.clean import reading
from src.lex.sound import VOWEL, marked

PAIRS = ("דר", "הח", "בכ", "גנ", "וז", "וי", "סם", "שת", "עצ", "טמ")
END = dict(zip("ךםןףץ", "כמנפצ"))


def _spellings(db):
    """letters -> its commonest pointing, sound, gloss, a verse, and how often that is"""
    out = {}
    for r in db.execute("SELECT bare, text, sound, gloss, verse, count(*) AS n FROM word w JOIN verse v ON v.id = w.verse WHERE plane = 'hebrew' AND length(bare) BETWEEN 2 AND 5 GROUP BY bare, sound, text ORDER BY n DESC, place"):
        if r["bare"] not in out and any(m in VOWEL for _, marks in marked(r["text"]) for m in marks):
            out[r["bare"]] = r
    return out


def _view(row):
    return {"letters": row["bare"], "word": reading(row["text"]), "sound": row["sound"], "gloss": row["gloss"], "verse": row["verse"]}


def drill(db, pair, many=10):
    """[{at, choice, words}]: two real words that differ in one place, where one has the first letter and the other the second."""
    if len(pair) != 2 or pair[0] not in END and not "א" <= pair[0] <= "ת":
        raise ValueError("Choose two letters.")
    one, two = pair
    every, rows = _spellings(db), []
    for bare, row in every.items():
        for at, ch in enumerate(bare):
            if ch == one:
                other = every.get(bare[:at] + two + bare[at + 1:])
                if other:
                    rows.append((-min(row["n"], other["n"]), bare, at, row, other))
    out, used = [], collections.Counter()
    for _, bare, at, a, b in sorted(rows, key=lambda r: r[:3]):
        if used[at] < many // 2 + 1:  # not always the same place in the word
            used[at] += 1
            out.append({"at": at, "choice": [one, two], "words": [_view(a), _view(b)]})
            if len(out) == many:
                break
    return out
