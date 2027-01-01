"""Flag a sneer, a boast, or a line where the program speaks for God."""

import re
from pathlib import Path

_HITS = (
    r"\bidiots?\b",
    r"\bmorons?\b",
    r"\bstupid people\b",
    r"\bgod wants you\b",
    r"\bgod means that\b",
    r"\bgod told me\b",
    r"\byou must believe\b",
    r"\bthe bible proves you\b",
    r"\bonly an idiot\b",
)
_PATTERN = re.compile("|".join(_HITS), re.IGNORECASE)


def flags(text):
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        if _PATTERN.search(line):
            found.append((number, line.strip()))
    return found


def flags_in(paths):
    found = []
    for path in paths:
        path = Path(path)
        for item in flags(path.read_text(encoding="utf-8")):
            found.append((str(path),) + item)
    return found
