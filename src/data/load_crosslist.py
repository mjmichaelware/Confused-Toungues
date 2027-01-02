"""The public cross-reference list: seven files, each directed row with its votes. A range comes as two rows, its first verse and its last."""

import functools
import re

from src.data.books import all_books, by_english
from src.data.fetch import opened

ROW = re.compile(r"VALUES \('([^']*)', (\d+), (\d+), '([^']*)', (\d+), (\d+), (\d+), (-?\d+)\)")
OTHER_NAMES = {"Revelation of John": "Revelation", "I": "1", "II": "2", "III": "3"}


@functools.cache
def _osis(name):
    first, _, rest = name.partition(" ")
    name = OTHER_NAMES.get(name) or (f"{OTHER_NAMES[first]} {rest}" if first in OTHER_NAMES else name)
    return by_english(name).osis


@functools.cache
def links():
    """(verse, first verse it points to, last verse) -> votes, all in English numbers."""
    out = {}
    for index in range(7):
        with opened(f"formats/psql/extras/cross_references_{index}.sql") as handle:
            for line in handle:
                for book, chapter, verse, other, chapter2, start, end, votes in ROW.findall(line):
                    there = f"{_osis(other)}.{chapter2}"
                    out[f"{_osis(book)}.{chapter}.{verse}", f"{there}.{start}", f"{there}.{end}"] = int(votes)
    return out


def pairs():
    """Unordered pairs of verses: direction and the end of a range are ignored."""
    return {tuple(sorted((a, b))) for a, b, _ in links()}


def across():
    """How many pairs join the two Testaments."""
    hebrew = {book.osis for book in all_books("hebrew")}
    return sum((a.split(".")[0] in hebrew) != (b.split(".")[0] in hebrew) for a, b in pairs())
