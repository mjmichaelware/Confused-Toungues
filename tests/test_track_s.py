"""Tests for the Hebrew load, the codes, the lexicon and the chant marks."""

import os
import unittest
from pathlib import Path

os.environ.setdefault("CT_DATA", "/tmp/ct-data")
DATA = Path(os.environ["CT_DATA"])

from src.data.accents import MARKS, prose_atnah, split_after
from src.data.clean import letters
from src.data.grammar import decode_morph
from src.data.load_hebrew import margins, mismatches, split_word, verses, word_count
from src.data.load_lexicon import broken_roots, entries


class HebrewText(unittest.TestCase):
    def test_verse_and_word_totals(self):
        rows = verses(DATA)
        self.assertEqual(len(rows), 23213)
        self.assertEqual(word_count(rows), 305507)

    def test_every_piece_has_a_tag_and_mismatches_are_listed(self):
        rows = verses(DATA)
        listed = mismatches(rows)
        self.assertGreater(len(listed), 0)
        for _, words in rows:
            for word in words:
                parts, _ = split_word(word)
                for part in parts:
                    self.assertTrue(part["tag"])

    def test_margin_does_not_inflate_the_word_total(self):
        rows = verses(DATA)
        found = margins(DATA)
        self.assertEqual(word_count(rows), 305507)
        # The book says 1,382. The pinned files contain 1,260 qere notes. Not padded.
        self.assertEqual(len(found), 1260)

    def test_every_code_decodes(self):
        unknown = []
        for _, words in verses(DATA):
            for word in words:
                for part in decode_morph(word["morph"]):
                    if part["unknown"]:
                        unknown.append(word["morph"])
        self.assertEqual(unknown, [])


class Lexicon(unittest.TestCase):
    def test_entries_and_broken_roots_are_listed(self):
        rows = entries(DATA)
        self.assertEqual(len(rows), 8674)
        self.assertIsInstance(broken_roots(rows), list)


class Accents(unittest.TestCase):
    def test_thirty_one_marks_and_the_main_rest(self):
        self.assertEqual(len(MARKS), 31)
        once, prose = prose_atnah(verses(DATA))
        share = round(1000 * once / prose) / 10
        self.assertEqual(share, 92.1)

    def test_genesis_1_1_splits_after_god(self):
        rows = verses(DATA)
        self.assertEqual(rows[0][0], "Gen.1.1")
        left, right = split_after(rows[0][1])
        self.assertTrue(right)
        self.assertIn("אלהים", letters(left[-1]["text"]))


if __name__ == "__main__":
    unittest.main()
