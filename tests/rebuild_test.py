"""Atom S-025: two builds on one machine give equal tables, and what is in the tables is what is in the sources."""

import concurrent.futures
import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path

from src.data.__main__ import build
from src.data.load_all import TABLES


def _build(path):
    build(Path(path), say=lambda line: None)
    db = sqlite3.connect(path)
    return {t: hashlib.sha256(repr(db.execute(f"SELECT * FROM {t} ORDER BY 1, 2, 3").fetchall()).encode()).hexdigest() for t in TABLES}


class Rebuild(unittest.TestCase):
    def test_S025_two_builds_are_equal(self):
        with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ProcessPoolExecutor(2) as pool:
            paths = [str(Path(tmp) / f"{n}.db") for n in "ab"]
            one, two = pool.map(_build, paths)
            self.assertEqual(one, two)
            db = sqlite3.connect(paths[0])
            ask = lambda line: db.execute(line).fetchone()  # noqa: E731
            self.assertEqual(ask("SELECT count(*) FROM verse"), (23213 + 7939,))
            self.assertEqual(ask("SELECT count(*) FROM word WHERE verse IN (SELECT id FROM verse WHERE plane != 'greek')"), (305507,))
            self.assertEqual(ask("SELECT count(*), sum(verse LIKE 'Exod.%') FROM use WHERE language = 'H' AND lemma = 6763"), (41, 19))
            self.assertEqual(ask("SELECT gloss, greek_lemma FROM word WHERE verse = 'Gen.1.1' AND position = 2"), ("he created", 4160))
            self.assertEqual(ask("SELECT count(*) FROM margin"), (1260,))
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
