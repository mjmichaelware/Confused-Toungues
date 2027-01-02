"""Track X: sounds, forms, partners, twins, search and the word page. Hand lists were read through by eye, not made by the code they test."""

import collections
import json
import re
import unittest
from pathlib import Path

from src.data.clean import greek_letters, letters, reading
from src.data.store import connect
from src.lex import company, example, forms, loss, page, partner, refs, roots, search, sound, twins
from src.lex.words import Words

HAND = Path(__file__).with_name("hand")
LEX = Path(__file__).resolve().parents[1] / "src" / "lex"
BOOK = Path(__file__).resolve().parents[1]
DB = connect(readonly=True)
WORDS = Words(DB)
PARTNERS = partner.Partners(WORDS)


def lines(name):
    return (HAND / name).read_text(encoding="utf-8").splitlines()


def found(text, top=5):
    return [f"{w['language']}{w['number']}" for w in search.words(DB, text, top)]


class Sounds(unittest.TestCase):
    def test_X01_hand_checked_sounds(self):
        rows = [line.split() for line in lines("sounds.txt")]
        self.assertGreaterEqual(len(rows), 200)
        for word, want in rows:
            self.assertEqual(sound.say(word), want, word)

    def test_X02_syllables_of_the_first_verse(self):
        want = "בְּרֵא|שִׁית בָּ|רָא אֱלֹ|הִים אֵת הַ|שָּׁ|מַ|יִם וְאֵת הָ|אָ|רֶץ"
        rows = [r["text"] for r in DB.execute("SELECT text FROM word WHERE verse = 'Gen.1.1' ORDER BY position")]
        mine = [[(letters(a), b) for a, b in sound.syllables(text)] for text in rows]
        self.assertEqual([[a for a, _ in word] for word in mine], [[letters(s) for s in word.split("|")] for word in want.split()])
        self.assertEqual([b for word in mine for _, b in word],
                         "open closed open open open closed closed closed open open closed closed open open closed".split())

    def test_X03_letters(self):
        rows = json.loads((LEX / "letters.json").read_text(encoding="utf-8"))
        self.assertEqual((len(rows), sum(r["final"] for r in rows)), (27, 5))
        self.assertEqual("".join(r["shape"] for r in rows if not r["final"]), "אבגדהוזחטיכלמנסעפצקרשת")
        self.assertEqual([r["value"] for r in rows if not r["final"]], [*range(1, 11), *range(20, 101, 10), 200, 300, 400])


class Parts(unittest.TestCase):
    def test_X04_every_form_shown_is_in_the_text(self):
        for n in (8104, 1696, 6763, 430, 7200):
            have = {reading(u.text) for u in WORDS.uses[n]}
            rows = page.get(DB, "H", n)["forms"]
            self.assertTrue(rows)
            self.assertEqual([r["text"] for r in rows if r["text"] not in have], [], n)
        self.assertEqual(sum(r["times"] for r in page.get(DB, "H", 6763)["forms"]), 41)

    def test_X05_stems(self):
        found_stems = forms.stems(WORDS.uses[8104])
        self.assertEqual(found_stems[0][0], "qal")
        self.assertGreater(found_stems[0][1], .8 * sum(c for _, c in found_stems))

    def test_X06_greek_behind_tsela(self):
        got = PARTNERS.greek(6763)
        self.assertEqual(got["partners"][0]["form"], "πλευρά")
        self.assertTrue(any(greek_letters(f).startswith("κλιτ") for f in got["other"]["forms"]))
        self.assertGreater(got["none"], 0)
        self.assertEqual(got["places"], 40)

    def test_X07_hebrew_behind_nomos(self):
        got = PARTNERS.hebrew(3551)
        self.assertEqual(got[0]["number"], 8451)
        self.assertGreater(got[0]["percent"], 50)

    def test_X08_english(self):
        self.assertEqual(partner.plain("he had blessed"), partner.plain("blessed"))
        self.assertEqual(partner.plain("[was] coming (now)"), "coming")
        self.assertEqual(PARTNERS.english(853), [])
        self.assertIn("It is a small word", (BOOK / "web" / "js" / "word.js").read_text(encoding="utf-8"))

    def test_X09_look_alikes(self):
        self.assertIn(312, twins.look_alikes(WORDS, 259))

    def test_X10_same_letters(self):
        self.assertIn(1696, twins.same_letters(WORDS, 1697))

    def test_X11_company(self):
        self.assertIn(3427, [n for n, _ in company.company(WORDS, 3678, top=6)])

    def test_X12_examples_are_short(self):
        for n in WORDS.order[:1500]:
            verse = example.example(WORDS, n)
            if verse:
                self.assertTrue(4 <= WORDS.length[verse] <= 14, (n, verse))
                self.assertIn(n, WORDS.numbers[verse])

    def test_X13_needs_never_loop(self):
        for n in WORDS.order[:1500]:
            verse = example.example(WORDS, n)
            if verse:
                before, after = example.needs(WORDS, n, verse)
                self.assertTrue(all(WORDS.rank[x] < WORDS.rank[n] for x in before) and all(WORDS.rank[x] > WORDS.rank[n] for x in after))

    def test_X14_glosses(self):
        rows = json.loads((LEX / "glosses.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(rows), 420)
        self.assertEqual([r for r in rows if re.match("(than|o) ", r["gloss"].lower()) or r["number"] not in WORDS.lemma], [])
        missing = [n for n in WORDS.order[:400] if not WORDS.lemma[n]["gloss"]]
        self.assertEqual(missing, [])

    def test_X20_scatter(self):
        self.assertGreater(loss.scatter(PARTNERS, 2617)["bits"], 5 * loss.scatter(PARTNERS, 2091)["bits"])
        self.assertIsNone(loss.scatter(PARTNERS, 1966))

    def test_X21_notes(self):
        notes = json.loads((LEX / "notes.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(notes), 200)
        for code, row in notes.items():
            self.assertTrue(row["note"].strip("\"").endswith((".", "?")), code)
            held = DB.execute("SELECT 1 FROM use WHERE language = ? AND lemma = ? AND verse = ?", (code[0], int(code[1:]), row["verse"])).fetchone()
            self.assertTrue(held, f"{row['verse']} does not hold {code}")

    def test_X22_root_is_last_and_marked(self):
        self.assertIn("not proof", roots.root(WORDS, 2617)["note"])
        self.assertIsNone(roots.root(WORDS, 2616))
        text = (BOOK / "web" / "js" / "word.js").read_text(encoding="utf-8")
        drawn = text[text.index("async function hebrewParts"):text.index("function greekParts")]
        self.assertGreater(drawn.index("body.root"), max(drawn.index(x) for x in ("english(", "greekPartners(", "example(", "forms(", "confused(", "body.company")))


class Looking(unittest.TestCase):
    def test_X16_many_spellings_one_word(self):
        for text in ("hesed", "chesed", "khesed", "Hesed", "חסד", "חֶסֶד", "H2617", "2617", "mercy", "lovingkindness", "loyal love"):
            self.assertIn("H2617", found(text, 6), text)
        for text, first in {"shalom": "H7965", "nephesh": "H5315", "ruach": "H7307", "torah": "H8451", "logos": "G3056", "λόγος": "G3056", "tzela": "H6763"}.items():
            self.assertEqual(found(text)[0], first, text)
        self.assertEqual(found(""), [])

    def test_X17_half_remembered(self):
        cases = {"money root evil": "1Tim.6.10", "valley of the shadow of death": "Ps.23.4", "the truth will set you free": "John.8.32", "wolf dwell with the lamb": "Isa.11.6",
                 "thou shalt not steal": "Exod.20.15", "you shall not steal": "Exod.20.15", "eye for an eye": "Exod.21.24", "i know the plans i have for you": "Jer.29.11"}
        for text, want in cases.items():
            self.assertIn(want, [v["verse"] for v in search.verses(DB, text, 6)], text)
        self.assertEqual(search.verses(DB, "qqqq zzzz"), [])

    def test_X18_written_styles(self):
        def flat(p):
            if not p:
                return "none"
            end = ".".join(str(x) for x in (p["end_chapter"], p["end"]) if x)
            return ".".join(str(x) for x in (p["book"], p["chapter"], p["verse"]) if x) + (f"-{end}" if end else "")
        rows = [line.split("|") for line in lines("references.txt")]
        self.assertGreaterEqual(len(rows), 200)
        for text, want in rows:
            self.assertEqual(flat(refs.parse(text)), want, text)
        self.assertEqual(refs.verses(DB, refs.parse("Joel 2:28")), ["Joel.3.1"])
        self.assertEqual(len(refs.verses(DB, refs.parse("Gen 1:31-2:3"))), 4)
        self.assertEqual([p["book"] for p, _, _ in refs.find_all("He said John 3:16, then 1 Cor 13:4-7, also Genesis 3")], ["John", "1Cor", "Gen"])

    def test_X19_loss_in_bits(self):
        printed = json.loads((BOOK / "book" / "measured.json").read_text(encoding="utf-8"))["translation"]
        self.assertEqual(json.loads(json.dumps(loss.whole(DB))), printed)


class WordPage(unittest.TestCase):
    def test_X15_book_and_app_agree(self):
        """All 800 printed word pages, line by line, against the app's records."""
        text = (BOOK / "docs" / "Hebrew_Book_of_Knowledge.txt").read_text(encoding="utf-8")
        blocks = re.findall(r"(?m)^#### W-(\d{4}) (.*)\n((?:(?!#).*\n)+)", text)
        self.assertEqual(len(blocks), 800)
        keys = None
        for rank, head, body in blocks:
            printed = {line.split(":")[0]: line for line in body.splitlines()}
            record = page.get(DB, "H", int(re.match(r"ENTRY: H(\d+)", body)[1]))
            keys = keys or list(record)
            self.assertEqual(list(record), keys)
            self.assertEqual((record["rank"], f"{record['word']} {record['sound']}: {record['gloss']}"), (int(rank), head))
            mine = {line.split(":")[0]: line for line in page.as_printed(record)}
            for key in ("ENTRY", "WHERE", "STEMS", "ENGLISH", "KING JAMES", "GREEK", "SAME LETTERS", "LOOKS LIKE", "KEEPS COMPANY WITH"):
                self.assertEqual(mine.get(key), printed.get(key), f"W-{rank}")

    def test_tsela_record(self):
        record = page.get(DB, "H", 6763)
        every = [f"{book}.{at}" for book, found_at in record["uses"].items() for at in found_at]
        self.assertEqual((len(every), len(record["uses"]["Exod"])), (41, 19))
        self.assertEqual(collections.Counter(every), collections.Counter(u.verse for u in WORDS.uses[6763]))
