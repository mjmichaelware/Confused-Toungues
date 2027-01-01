"""The database builds from nothing, and a second run does not change it."""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("CT_DATA", "/tmp/ct-data")

from src.data.__main__ import NoRoom, build, sources

DATA = Path(os.environ["CT_DATA"])
GREEK = Path("/tmp/srcget/macula-greek")
MORPH = Path("/tmp/srcget/morphhb")


class LoadAll(unittest.TestCase):
    def test_a_full_disk_is_refused_before_any_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(NoRoom):
                build(DATA, Path(tmp) / "book.db", sources(GREEK, MORPH), need=10**18)

    def test_two_runs_write_the_same_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "book.db"
            source = sources(GREEK, MORPH)
            first = build(DATA, path, source)
            second = build(DATA, path, source)
        self.assertEqual(first, second)
        self.assertEqual(first["verses"], 23213)
        self.assertEqual(first["words"], 305507)
        self.assertEqual(first["greek_verses"], 7939)
        self.assertGreater(first["gloss_matched"] / first["gloss_pieces"], 0.99)
        self.assertEqual(first["verse_rows"], 23213 + 7939)
        self.assertGreater(first["word_rows"], 305507)
        self.assertEqual(first["use_rows"], first["uses"])
        self.assertEqual(first["lemma_rows"], first["lemmas"])


if __name__ == "__main__":
    unittest.main()
