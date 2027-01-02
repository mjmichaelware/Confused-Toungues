"""Claims as people say them, read from the book's own files in book/claims. The signs are explained in format.md."""

import functools
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[2] / "book" / "claims"
FIELDS = {"s": "says", "n": "does_not", "o": "argued", "a": "aloud"}


class BadLine(Exception):
    """A line that does not follow format.md, with its file and place."""


def parse(text, name="claims"):
    """[claim] from one file's text. Keys: section, claim, at, verses, words, compare, absent, and the fields that are there."""
    out, section, now = [], "", None
    for place, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        sign, rest = line[0], line[2:].strip()
        if sign == "#":
            section = rest
        elif sign == "=":
            now = {"section": section, "claim": rest, "at": f"{name}:{place}", "verses": [], "words": [], "compare": [], "absent": []}
            out.append(now)
        elif now is None:
            raise BadLine(f"{name}:{place}: a claim must start with = before {line[:40]!r}")
        elif sign == "@":
            now["verses"] = rest.split()
        elif sign in "wk":
            now["words" if sign == "w" else "compare"] = rest.split()
        elif sign == "x":
            where, *codes = rest.split()
            now["absent"] += [[where, code] for code in codes]
        elif sign in FIELDS:
            now[FIELDS[sign]] = rest
        else:
            raise BadLine(f"{name}:{place}: {sign!r} is not one of the signs in format.md")
    return out


def missing(claim):
    """Names of the parts a finished claim must have and this one does not. What is still argued may be left out."""
    return [name for name in ("verses", "words", "says", "does_not", "aloud") if not claim.get(name)]


@functools.cache
def claims():
    """All claims in book order. The number of a claim is its place here, from 1, and never changes: new claims go at the end."""
    out = []
    for file in sorted(FOLDER.glob("*.txt")):
        out += parse(file.read_text(encoding="utf-8"), file.name)
    return out
