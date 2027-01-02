"""Live counts inside a claim. {H6763} is all uses, {H6763 Exod} is one book, {H4397 Exod.12} one chapter, {H157+H3701} is verses that hold both."""

import re

SPOT = re.compile(r"\{([HG]\d+(?:\+[HG]\d+)*)(?: ([\w.]+))?\}")
TYPED = re.compile(r"(?:(\w+) )?(?<![\d:.])(\d[\d,]* (?:uses|times))\b")


def count(db, codes, book=None):
    """How many uses one number has, or how many verses hold all of several."""
    inside = (" AND verse LIKE ?", (book + ".%",)) if book else ("", ())
    if len(codes) == 1:
        return db.execute("SELECT count(*) FROM use WHERE language = ? AND lemma = ?" + inside[0], (codes[0][0], int(codes[0][1:]), *inside[1])).fetchone()[0]
    each = ["SELECT verse FROM use WHERE language = ? AND lemma = ?" + inside[0]] * len(codes)
    return db.execute(f"SELECT count(*) FROM ({' INTERSECT '.join(each)})", [x for c in codes for x in (c[0], int(c[1:]), *inside[1])]).fetchone()[0]


def fill(db, text):
    """The text with each marked spot replaced by its count today."""
    return SPOT.sub(lambda m: f"{count(db, m[1].split('+'), m[2]):,}", text)


def typed_counts(text):
    """Counts written by hand, which go stale. 'Psalm 82 uses' and 'Matthew 8:17 uses' are a place and a verb, not a count."""
    return [m[2] for m in TYPED.finditer(SPOT.sub("", text)) if not (m[1] or "").istitle()]
