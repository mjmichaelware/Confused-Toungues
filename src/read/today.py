"""One verse you can nearly read. Nothing is counted and nothing is lost by staying away."""

from src.data.books import title
from src.learn import met, ready
from src.read import graded


def verse(db, mine):
    """{verse, title, new}: the next of the first hundred that you have not read, and after those a verse with one new word at most. None when there is none."""
    read, known = met.names(mine, "verse"), met.words(mine)
    for ref, new in graded.verses(db):
        if ref not in read:
            return {"verse": ref, "title": title(ref), "new": [w for w in new if w["number"] not in known]}
    found = ready.verses(db, mine, 1)
    return {key: found[0][key] for key in ("verse", "title", "new")} if found else None
