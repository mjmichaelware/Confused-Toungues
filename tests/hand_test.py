"""Atom Q-05: ten words counted by reading, against the same words counted by the program."""

import collections
import re
import unittest
from pathlib import Path

from src.data.store import connect

PLACE = re.compile(r"([\w.]+?\.\d+\.\d+)(?:x(\d+))?(\?)?$")


def read():
    """[(word, how many, {verse: times})]"""
    lines = (Path(__file__).parent / "hand" / "counts.txt").read_text(encoding="utf-8").splitlines()
    for line in lines:
        if line.startswith("H"):
            code, _, many, places, _ = (cell.strip() for cell in line.split(" | "))
            found = (PLACE.match(place) for place in places.split())
            yield code, int(many), {m[1]: int(m[2] or 1) for m in found}


class TenWords(unittest.TestCase):
    def test_Q05_hand_and_program_agree(self):
        rows, db = list(read()), connect(readonly=True)
        self.addCleanup(db.close)
        self.assertEqual(len({code for code, *_ in rows}), 10)
        for code, many, places in rows:
            self.assertEqual(sum(places.values()), many, code)
            mine = collections.Counter(r[0] for r in db.execute("SELECT verse FROM use WHERE language = 'H' AND lemma = ?", (int(code[1:]),)))
            self.assertEqual(dict(mine), places, code)


if __name__ == "__main__":
    unittest.main()
