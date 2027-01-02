"""Atom Q-17: open data has duties. Every source that is shown has its line, and what must stay apart stays apart."""

import re
import unittest

from src.data import fetch
from src.data.store import connect
from src.serve import how, shell
from tests.lines_test import ROOT

FREE = re.compile(r"(text )?public domain(; (tags|markup) CC BY 4\.0)?|CC BY( 4\.0)?")  # may be mixed into one book, with a name beside it
APART = re.compile(r"CC BY-SA|CC BY-NC|share.?alike|non.?commercial|GPL", re.I)
OURS = {"water.svg", "LICENCES.txt"}  # drawn or written for this book


def unnamed(pins, credits):
    """Sources in use that the page of credits does not name, or names without the licence they are under."""
    def named(pin):
        name, needs = pin["repository"].lower(), "CC BY" if "CC BY" in pin["licence"] else "Public domain"
        return any(name in " ".join(row).lower() and needs in row[3] and row[2] for row in credits)
    return sorted({pin["repository"] for pin in pins if not named(pin)})


class Licences(unittest.TestCase):
    def test_Q17_every_source_has_its_line(self):
        self.assertEqual(unnamed(fetch.PINS, how.markdown("CREDITS.md")), [])
        later = {"repository": "somebody/new-words", "licence": "CC BY 4.0"}
        self.assertEqual(unnamed([*fetch.PINS, later], how.markdown("CREDITS.md")), ["somebody/new-words"])  # a source added later is noticed

    def test_Q17_share_alike_data_stays_apart(self):
        for pin in fetch.PINS:
            self.assertRegex(pin["licence"], rf"^({FREE.pattern})$", pin["repository"])
            self.assertNotRegex(pin["licence"], APART)
        for row in how.markdown("CREDITS.md"):
            self.assertNotRegex(row[3], APART, row[0])

    def test_Q17_nothing_is_loaded_that_is_not_pinned(self):
        """Every address the loader reads from is in the list of sources, so none can slip in without a licence."""
        known = {pin["repository"] for pin in fetch.PINS}
        for at in (ROOT / "src").rglob("*.py"):
            for name in re.findall(r"raw\.githubusercontent\.com/([\w.-]+/[\w.-]+)", at.read_text(encoding="utf-8")):
                self.assertIn(name, known, at.name)
        db = connect(readonly=True)
        self.addCleanup(db.close)
        self.assertGreater(db.execute("SELECT count(*) FROM word").fetchone()[0], 400_000)

    def test_Q17_fonts_and_pictures_are_named(self):
        named, beside = " ".join(row[0] for row in how.markdown("CREDITS.md")), (ROOT / "web" / "fonts" / "LICENCES.txt").read_text(encoding="utf-8")
        for family in ("Frank Ruhl Libre", "EB Garamond", "Heebo", "Noto Serif Hebrew"):
            self.assertIn(family, named)
            self.assertIn(family, beside)
        self.assertEqual(beside.count("SIL OPEN FONT LICENSE Version 1.1"), 2)  # one for each of the two families that send it whole
        for name in {*shell.files(), *shell.LATER}:
            last = name.rpartition("/")[2]
            if name.endswith(".woff2"):
                self.assertIn(last, beside)  # the list beside the fonts says which file is which
            elif not name.endswith((".js", ".css", ".html", ".json")):
                self.assertIn(last, OURS, name)

    def test_Q17_their_own_words_are_kept(self):
        """Atom R-03: the line each maker asks for, word for word."""
        asked = " ".join(row[2] for row in how.markdown("CREDITS.md"))
        for line in ("Original work of the Open Scriptures Hebrew Bible available at https://github.com/openscriptures/morphhb", "MACULA Hebrew Linguistic Datasets, available at https://github.com/Clear-Bible/macula-hebrew/",
                     "The Greek New Testament: SBL Edition. Copyright 2010 Society of Biblical Literature and Logos Bible Software", "www.STEPBible.org"):
            self.assertIn(line, asked)


if __name__ == "__main__":
    unittest.main()
