"""Hand-written notes that stand beside a verse: how it has been read, and where the old copies differ."""

import functools
import json
from pathlib import Path

HERE = Path(__file__).parent


@functools.cache
def _all(name):
    out = {}
    for row in json.loads((HERE / name).read_text(encoding="utf-8")):
        out.setdefault(row["verse"], []).append(row)
    return out


def notes(name, verse):
    """The rows of readings.json or manuscripts.json for one verse."""
    return _all(name).get(verse, [])
