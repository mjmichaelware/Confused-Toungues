"""Atom S-025: a fresh build equals the one this device already has, and what is in the tables is what is in the sources."""

import concurrent.futures
import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path

from src.data.__main__ import build
from src.data.load_all import TABLES
from src.data.store import book_path


FROM_SOURCES = [t for t in TABLES if t not in ("link", "held")]  # those two are filled later, by python3 -m src.link, and tested in links_test


def _prints(path):
    db = sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode=ro", uri=True)
    wide = {t: len(db.execute(f"SELECT * FROM {t} LIMIT 0").description) for t in FROM_SOURCES}
    return {t: hashlib.sha256(repr(db.execute(f"SELECT * FROM {t} ORDER BY {', '.join(map(str, range(1, min(n, 3) + 1)))}").fetchall()).encode()).hexdigest() for t, n in wide.items()}


def _fresh(path):
    build(Path(path), say=lambda line: None)
    return _prints(path)


class Rebuild(unittest.TestCase):
    def test_S025_two_builds_are_equal(self):
        with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ProcessPoolExecutor(2) as pool:
            path = str(Path(tmp) / "again.db")
            held, fresh = pool.submit(_prints, str(book_path())), pool.submit(_fresh, path)
            self.assertEqual(held.result(), fresh.result(), "The book on this device differs from a fresh one. If the code has changed, run: python3 -m src.data")
            db = sqlite3.connect(path)
            ask = lambda line: db.execute(line).fetchone()  # noqa: E731
            self.assertEqual(ask("SELECT count(*) FROM verse"), (23213 + 7939,))
            self.assertEqual(ask("SELECT count(*) FROM word WHERE verse IN (SELECT id FROM verse WHERE plane != 'greek')"), (305507,))
            self.assertEqual(ask("SELECT count(*), sum(verse LIKE 'Exod.%') FROM use WHERE language = 'H' AND lemma = 6763"), (41, 19))
            self.assertEqual(ask("SELECT gloss, greek_lemma FROM word WHERE verse = 'Gen.1.1' AND position = 2"), ("he created", 4160))
            self.assertEqual(ask("SELECT count(*) FROM margin"), (1260,))
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            db.close()
