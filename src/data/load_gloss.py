"""MACULA gloss rows. Quotes inside a gloss are not special."""

import csv
from pathlib import Path


def rows(data):
    path = Path(data) / "src" / "mh.tsv"
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE)
        return list(reader)
