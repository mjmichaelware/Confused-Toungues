"""The gloss file and the Hebrew file are joined by letters."""

import os
import unittest
from pathlib import Path

os.environ.setdefault("CT_DATA", "/tmp/ct-data")
DATA = Path(os.environ["CT_DATA"])

from src.data.load_gloss import join, rows
from src.data.load_hebrew import verses


class GlossJoiner(unittest.TestCase):
    def test_over_99_percent_and_the_rest_are_listed(self):
        report = join(verses(DATA), rows(DATA))
        share = report["matched"] / report["pieces"]
        self.assertGreater(share, 0.99, f"{report['matched']} of {report['pieces']}")
        self.assertNotIn("Gen.1.1", report["verses"])
        self.assertIn("Gen.8.17", report["verses"])
        self.assertEqual(len(report["verses"]), len(set(report["verses"])))


if __name__ == "__main__":
    unittest.main()
