"""Atom Q-04: the numbers printed in the book, against the same numbers from the new code.

book/measured.json and book/measured_links.json were written by the book's own tools, which count by themselves and share only the sound of words with src.
The numbers that rest on links are compared in tests/links_test.py and the loss in translation in tests/words_test.py; the last test here sees to it that none is left out.
"""

import collections
import json
import re
import unittest
from pathlib import Path

from src.data import accents, load_crosslist, load_english, load_gloss, load_hebrew, uses
from src.data.books import all_books

ROOT = Path(__file__).resolve().parents[1]
BOOK = json.loads((ROOT / "book" / "measured.json").read_text(encoding="utf-8"))
# Where each group of printed numbers is compared. m is measured.json and l is measured_links.json.
COMPARED = {"m": {"size": "test_size", "coverage": "test_coverage", "accents": "test_accents", "openbible": "test_public_list", "mirrors": "test_returning_words", "links": "test_K06", "translation": "test_X19"},
            "l": {"deep_mirrors": "test_K26", "same_order": "test_K26", "chapters": "test_K27", "across": "test_K10", "sources": "test_K32", "bridge": "test_K17"}}


def returning(lines):
    """Of two words that each come twice: turned around, in step, or one after the other"""
    found = collections.Counter()
    for words in lines:
        at = collections.defaultdict(list)
        for i, word in enumerate(words):
            at[word].append(i)
        twice = sorted(places for places in at.values() if len(places) == 2)
        for i, (_, first_end) in enumerate(twice):
            for start, end in twice[i + 1:]:
                found["ABBA" if end < first_end else "ABAB" if start < first_end else "AABB"] += 1
    return dict(found, mirror_percent=round(100 * found["ABBA"] / (found["ABBA"] + found["ABAB"]), 1))


class BookNumbers(unittest.TestCase):
    maxDiff = 2000

    def test_size(self):
        every = [len(us) for us in uses.uses().values()]
        n = len(load_hebrew.verses())
        english = sum(ref.split(".")[0] in {book.osis for book in all_books()} for ref in load_english.verses())  # the file holds the Apocrypha too
        self.assertEqual((english, english * (english - 1) // 2, round(english * (english - 1) / 2 / (3840 * 2160), 1)), tuple(BOOK["size"][k] for k in ("bible_verses", "bible_pairs", "pairs_per_4k_pixel")))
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

    def test_returning_words(self):
        chapters = collections.OrderedDict()
        for (verse, _), words in zip(load_hebrew.verses(), uses.contents()):
            chapters.setdefault(verse.rsplit(".", 1)[0], []).extend(words)
        self.assertEqual({"verse": returning(uses.contents()), "chapter": returning(chapters.values())}, BOOK["mirrors"])

    def test_Q04_no_printed_number_is_left_out(self):
        printed = {(a, b) for at in (ROOT / "book" / "parts").glob("*.txt") for a, b in re.findall(r"\{([ml]):(\w+)", at.read_text(encoding="utf-8"))}
        self.assertGreater(len(printed), 9)
        tests = "\n".join(at.read_text(encoding="utf-8") for at in (ROOT / "tests").glob("*_test.py"))
        for book, group in printed:
            self.assertRegex(tests, rf"def {COMPARED[book][group]}\w*\(", group)


if __name__ == "__main__":
    unittest.main()
