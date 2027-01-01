"""Greek, King James, Latin, the verse map, and the cross-reference list."""

import json
import unittest
from pathlib import Path

from src.data.load_crosslist import read as read_cross
from src.data.load_english import added, plain, read as read_english
from src.data.load_greek import read as read_greek, verses as greek_verses
from src.data.load_hebrew import verses as hebrew_verses
from src.data.load_latin import english_psalm, read as read_latin
from src.data.versemap import differences, english_of

ROOT = Path(__file__).resolve().parents[1]
PINS = json.loads((ROOT / "src/data/pins.json").read_text(encoding="utf-8"))
GREEK = Path("/tmp/srcget/macula-greek")
BIBLES = Path("/tmp/srcget/open-bibles")
BASES = Path("/tmp/srcget/bible_databases")
MORPH = Path("/tmp/srcget/morphhb")


def pin(path):
    return next(row for row in PINS if row["path"] == path)


class GreekReader(unittest.TestCase):
    def test_verse_count_and_the_doubtful_passage(self):
        greek = pin("SBLGNT/tsv/macula-greek-SBLGNT.tsv")
        tei = [pin(path) for path in ("SBLGNT/tei/04-john.xml", "SBLGNT/tei/02-mark.xml")]
        words = read_greek(
            GREEK / greek["path"],
            greek["sha256"],
            [(GREEK / row["path"], row["sha256"]) for row in tei],
        )
        rows = greek_verses(words)
        self.assertEqual(len(rows), 7939)
        marked = {row["id"] for row in rows if row["doubtful"]}
        for chapter, verse in [(7, n) for n in (53,)] + [(8, n) for n in range(1, 12)]:
            self.assertIn(f"John.{chapter}.{verse}", marked)
        self.assertIn("Mark.16.9", marked)


class EnglishReader(unittest.TestCase):
    def test_second_samuel_shows_the_added_words(self):
        row = pin("eng-kjv.osis.xml")
        text = read_english(BIBLES / row["path"], row["sha256"])
        pieces = text["2Sam.21.19"]
        self.assertIn("the brother of", added(pieces))
        self.assertIn("Elhanan", plain(pieces))
        self.assertTrue(any(piece["added"] for piece in pieces))


class LatinReader(unittest.TestCase):
    def test_psalm_22_opens_as_psalm_23(self):
        row = pin("lat-clementine.usfx.xml")
        text = read_latin(BIBLES / row["path"], row["sha256"])
        self.assertIn("Dominus regit me", text["Ps.22.1"])
        self.assertEqual(english_psalm(22), 23)
        self.assertEqual(english_psalm(23), 24)
        self.assertIn("Domini est terra", text["Ps.23.1"])


class VerseNumberMap(unittest.TestCase):
    def test_every_hebrew_verse_finds_an_english_one(self):
        hebrew = [ref for ref, _ in hebrew_verses("/tmp/ct-data")]
        mapping = differences(MORPH / "wlc/VerseMap.xml", pin("wlc/VerseMap.xml")["sha256"])
        kjv = pin("eng-kjv.osis.xml")
        english = read_english(BIBLES / kjv["path"], kjv["sha256"])
        missing = [ref for ref in hebrew if english_of(ref, mapping) not in english]
        self.assertEqual(missing, [])


class CrossList(unittest.TestCase):
    def test_rows_and_pairs(self):
        files = [pin(f"formats/psql/extras/cross_references_{i}.sql") for i in range(7)]
        directed, pairs = read_cross([(BASES / row["path"], row["sha256"]) for row in files])
        self.assertEqual(len(directed), 432949)
        self.assertEqual(len(pairs), 381069)


if __name__ == "__main__":
    unittest.main()
