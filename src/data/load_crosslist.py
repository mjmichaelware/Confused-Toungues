"""The public cross-reference list, seven files, each directed row kept once."""

import re

from src.data.fetch import gate

_ROW = re.compile(
    r"VALUES \('([^']*)', (\d+), (\d+), '([^']*)', (\d+), (\d+), (\d+), (-?\d+)\)"
)


def read(files):
    """files is a list of (path, sha256). Returns directed rows and unordered pairs.

    A directed row is (from book, chapter, verse, to book, chapter, start, end) -> votes.
    A pair ignores direction and the end of a range.
    """
    directed = {}
    for path, digest in files:
        raw = gate(path, digest).decode("utf-8")
        for match in _ROW.finditer(raw):
            key = (
                match.group(1),
                int(match.group(2)),
                int(match.group(3)),
                match.group(4),
                int(match.group(5)),
                int(match.group(6)),
                int(match.group(7)),
            )
            directed[key] = int(match.group(8))
    pairs = set()
    for left_book, left_ch, left_vs, right_book, right_ch, right_start, _end in directed:
        left = (left_book, left_ch, left_vs)
        right = (right_book, right_ch, right_start)
        pairs.add(tuple(sorted((left, right))))
    return directed, pairs
