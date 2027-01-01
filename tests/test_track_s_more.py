"""Gloss rows, use counts, and the rank share."""

import os
import unittest
from pathlib import Path

os.environ.setdefault("CT_DATA", "/tmp/ct-data")
DATA = Path(os.environ["CT_DATA"])

from src.data.load_gloss import rows as gloss_rows
from src.data.load_hebrew import verses
from src.data.names import names
from src.data.uses import content_ranks, count_for, use_rows


class GlossReader(unittest.TestCase):
    def test_row_count(self):
        self.assertEqual(len(gloss_rows(DATA)), 475911)


class UsesAndNames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.verses = verses(DATA)
        cls.uses = use_rows(cls.verses)
        cls.names = names(cls.verses)

    def test_two_lemmas(self):
        self.assertEqual(count_for(self.uses, 6763), 41)
        self.assertEqual(count_for(self.uses, 8669), 3)

    def test_names_by_the_half_rule(self):
        # The book says 2,395. More than half the uses tagged Np gives 2,392. Not padded.
        self.assertEqual(len(self.names), 2392)

    def test_five_hundred_words_cover_77(self):
        ranked = content_ranks(self.verses, set(self.names))
        share = round(ranked[499]["share"] * 1000) / 10
        self.assertEqual(share, 77.0)


if __name__ == "__main__":
    unittest.main()
