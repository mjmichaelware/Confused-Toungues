"""Atom Q-04: the numbers printed in the book, against the same numbers from the new code.

book/measured.json was written by the book's own tools, which share no code with src. Links join this list at gate 5.
"""

import collections
import json
import unittest
from pathlib import Path

from src.data import accents, load_crosslist, load_gloss, load_hebrew, uses

BOOK = json.loads((Path(__file__).resolve().parents[1] / "book" / "measured.json").read_text(encoding="utf-8"))


class BookNumbers(unittest.TestCase):
    maxDiff = 2000

    def test_size(self):
        every = [len(us) for us in uses.uses().values()]
        n = len(load_hebrew.verses())
        mine = {"verses": n, "words": load_hebrew.word_count(), "lemmas": len(every), "once": every.count(1), "hebrew_pairs": n * (n - 1) // 2}
        self.assertEqual(mine, {key: BOOK["size"][key] for key in mine})

    def test_coverage(self):
        self.assertEqual(json.loads(json.dumps(uses.coverage())), BOOK["coverage"])

    def test_accents(self):
        self.assertEqual(json.loads(json.dumps(accents.count_marks())), BOOK["accents"])

    def test_public_list(self):
        mine = {"directed": len(load_crosslist.links()), "pairs": len(load_crosslist.pairs()), "cross_testament": load_crosslist.across(),
                "ezekiel_revelation": sum({a.split(".")[0], b.split(".")[0]} == {"Ezek", "Rev"} for a, b in load_crosslist.pairs())}
        self.assertEqual(mine, BOOK["openbible"])

    def test_stems(self):
        found = collections.Counter(r.stem for r in load_gloss.rows() if r.number is not None and r.stem and r.language == "H" and "unknown" not in r.stem)
        self.assertEqual(dict(found), dict(BOOK["stems"]))

    def test_four_words(self):
        for code, want in BOOK["probes"].items():
            found = uses.uses()[int(code[1:])]
            self.assertEqual((len(found), found[0].verse), (want["count"], want["first"]), code)
            self.assertEqual(dict(collections.Counter(use.verse.split(".")[0] for use in found)), want["books"], code)
