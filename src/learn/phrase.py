"""Read to the rest, breathe, go on: a verse in halves and then in quarters, cut where the scribes cut it."""

import collections

from src.data.accents import leaves, tree

Word = collections.namedtuple("Word", "text after")


def words(db, ref):
    return [Word(*r) for r in db.execute("SELECT text, after FROM word WHERE verse = ? ORDER BY position", (ref,))]


def lines(db, ref, deep=1):
    """[[positions]]: one list for each line. deep 1 gives halves and deep 2 quarters. A half that is one phrase stays whole."""
    node, every = tree(ref, words(db, ref)), []
    level = [node] if node is not None else []
    for _ in range(deep):
        level = [part for n in level for part in ((n,) if isinstance(n, int) or n[2] is None else n[:2])]
    for part in level:
        every.append(leaves(part))
    return every
