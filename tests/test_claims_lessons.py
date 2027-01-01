"""355 claims, read from the files the book already has."""

import unittest
from pathlib import Path

from src.claim.read import claims

ROOT = Path(__file__).resolve().parents[1]


class ClaimReader(unittest.TestCase):
    def test_355_records(self):
        rows = claims(ROOT / "book" / "claims")
        self.assertEqual(len(rows), 355)


if __name__ == "__main__":
    unittest.main()
