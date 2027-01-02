"""The answer desk: every claim is proved by the text, and everything that is not proved says so."""

import json
import re
import tempfile
import unittest
from pathlib import Path

from src.claim import beside, check, drawer, fill, find, history, packet, plain, read, store, tone
from src.data.store import OldTables, connect, mine
from tests import claims_bench

ROOT = Path(__file__).resolve().parents[1]
ALL = read.claims()


class Claims(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = connect(readonly=True)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def one(self, number):
        return ALL[number - 1]

    def test_C001_the_example_in_the_format_page_loads(self):
        example = re.search(r"(?s)```\n(.*?)```", (ROOT / "src/claim/format.md").read_text(encoding="utf-8"))[1]
        found = read.parse(example, "format.md")
        self.assertEqual(len(found), 1)
        self.assertEqual(read.missing(found[0]), [])
        self.assertEqual([p for p in check.problems(self.db, found) if "says the same" not in p], [])

    def test_C002_355_claims_with_file_and_line(self):
        self.assertEqual(len(ALL), 355)
        self.assertRegex(ALL[0]["at"], r"^\d\d_\w+\.txt:\d+$")
        name, line = ALL[200]["at"].split(":")
        self.assertEqual((read.FOLDER / name).read_text(encoding="utf-8").splitlines()[int(line) - 1], "= " + ALL[200]["claim"])
        with self.assertRaisesRegex(read.BadLine, "bad.txt:2"):
            read.parse("= A claim\nz what is this", "bad.txt")

    def test_C003_a_planted_wrong_number_is_caught(self):
        self.assertEqual(check.problems(self.db, ALL), [])
        for wrong, says in (({"words": ["H6764"]}, "H6764 is in none"), ({"verses": ["Gen.2.99"]}, "no verse Gen.2.99"), ({"says": ""}, "says is missing")):
            self.assertRegex("\n".join(check.problems(self.db, [self.one(16) | wrong])), says)

    def test_C004_a_word_called_absent_is_absent_from_the_whole_place(self):
        angel = next(c for c in ALL if ["Exod.12", "H4397"] in c["absent"])
        self.assertEqual(check.absence(self.db, angel), [])
        self.assertRegex(check.absence(self.db, {"at": "here", "absent": [["Exod", "H4397"]]})[0], r"not absent from Exod. It is in Exod\.3\.2")
        self.assertEqual(check.absence(self.db, {"at": "here", "absent": [["Exod.1", "H4397"]]}), [])  # chapter 1 is not chapter 14
        self.assertIn("H4399", check.relatives(self.db, "H4397"))

    def test_C005_counts_are_filled_and_none_is_typed(self):
        self.assertEqual(fill.fill(self.db, "{H6763} and {H6763 Exod} and {H157+H3701}"), "41 and 19 and 1")
        self.assertEqual(fill.typed_counts("It has 41 uses. Psalm 82 uses it, and 1 Timothy 3:11 uses it."), ["41 uses"])
        typed = [(c["at"], found) for c in ALL for field in read.FIELDS.values() if (found := fill.typed_counts(c.get(field, "")))]
        self.assertEqual(typed, [])
        for row in self.db.execute("SELECT * FROM claim"):
            self.assertNotRegex(" ".join(map(str, tuple(row))), r"[{}]")

    def test_C006_loading_again_leaves_355(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = connect(Path(tmp) / "b.db")
            self.addCleanup(copy.close)
            copy.execute("ATTACH ? AS book", (str(self.db.execute("PRAGMA database_list").fetchone()["file"]),))
            for table in ("verse", "use"):
                copy.execute(f"INSERT INTO main.{table} SELECT * FROM book.{table}")
            held = lambda: copy.execute("SELECT count(*), (SELECT count(*) FROM main.wording) FROM main.claim").fetchone()[:]  # noqa: E731
            store.build(copy), store.build(copy)
            self.assertEqual(held(), (355, 1065))
            store.build(copy, ALL[:-1])
            self.assertEqual(held(), (354, 1062))
            with self.assertRaisesRegex(store.Unproved, "H6764"):
                store.build(copy, [self.one(16) | {"words": ["H6764"]}])
            self.assertEqual(held(), (354, 1062))

    def test_C007_nine_of_ten_fresh_wordings_land_in_the_first_three(self):
        rows = claims_bench.questions()
        hits = sum(number in [f["number"] for f in find.find(self.db, text)] for number, text in rows)
        self.assertGreaterEqual(hits / len(rows), .9, f"{hits} of {len(rows)}")
        for text in ("what is the capital of france", "i like pizza", "asdf qwer", ""):
            self.assertEqual(find.find(self.db, text), [], text)

    def test_C008_each_claim_has_three_everyday_wordings(self):
        wordings = json.loads(store.WORDINGS.read_text(encoding="utf-8"))
        self.assertEqual(set(wordings), {c["claim"] for c in ALL})
        every = [w for three in wordings.values() for w in three]
        self.assertEqual((len(every), len(set(every))), (1065, 1065))
        self.assertEqual([w for w in every if tone.sneers(w)], [])

    def test_C009_every_fact_has_an_id_and_a_source(self):
        for made in [packet.for_claim(self.db, n) for n in range(1, 356)] + [packet.for_text(self.db, t) for t in ("Jesus wept because he was sad", "Ruth 1:16", "spirit", "zzz")]:
            for fact in packet.facts(made):
                self.assertTrue(fact["id"] and fact["source"], made["claim"])
            self.assertEqual(len({f["id"] for f in packet.facts(made)}), len(packet.facts(made)), made["claim"])
            self.assertLessEqual(len(made["words"]), packet.MOST)

    def test_C010_an_answer_with_no_model_and_no_network(self):
        text = plain.text(packet.for_claim(self.db, 16))
        for head in ("PASSAGE: Genesis 2:21", "WORD: צֵלָע tsela: side. 41 uses", "SAYS:", "DOES NOT SAY:", "STILL ARGUED:", "SAY IT:"):
            self.assertIn(head, text)
        new = plain.text(packet.for_text(self.db, "Jesus wept because he was sad"))
        self.assertIn("Nobody has checked this one", new)
        self.assertIn("This does not mean that nobody argues about it", new)
        self.assertIn("No verse was found", plain.text(packet.for_text(self.db, "zzz qqq")))
        for file in (ROOT / "src/claim").glob("*.py"):
            self.assertNotRegex(file.read_text(encoding="utf-8"), r"import (urllib|http|socket|requests)")

    def test_C012_readings_are_approved_or_marked(self):
        rows = [r for c in ALL for v in c["verses"] for r in beside.notes("readings.json", v)]
        every = json.loads((ROOT / "src/claim/readings.json").read_text(encoding="utf-8"))
        self.assertEqual(len(every), 60)
        self.assertTrue(rows)
        names = {c["claim"] for c in ALL}
        for r in every:
            self.assertIn(r["claim"], names)
            self.assertTrue(r["mark"] == "not yet" or r["who"] != "not yet", r["claim"])

    def test_C014_every_note_on_the_copies_has_a_source_or_a_mark(self):
        every = json.loads((ROOT / "src/claim/manuscripts.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len({r["verse"] for r in every}), 80)
        for r in every:
            self.assertTrue(self.db.execute("SELECT 1 FROM verse WHERE id = ?", (r["verse"],)).fetchone() or r["verse"] == "Rom.16.24", r["verse"])
            self.assertIn(r["mark"], ("seen", "not yet checked"))
            self.assertEqual(r["source"] == "from memory", r["mark"] != "seen", r["verse"])
            self.assertEqual(tone.voice(r["note"]), [], r["verse"])
            if r["source"].startswith("SBL"):
                self.assertTrue(r["quote"], r["verse"])

    def test_C013_the_voice_is_flat(self):
        for line in ("That reading is stupid.", "Everyone knows this.", "No other book shows this.", "God told me to write it."):
            self.assertTrue(tone.voice(line), line)
        self.assertEqual(tone.voice('The fool says "stupid" in his heart.'), [])
        written = [line for c in ALL for field in read.FIELDS.values() if (line := c.get(field))]
        written += [line for f in (ROOT / "book/parts").glob("*.txt") for line in f.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(tone.voice(line), line[:120]) for line in written if tone.voice(line)], [])

    def test_C018_say_it_lines_are_for_a_neighbor(self):
        self.assertTrue(tone.college("This is about justification."))
        self.assertEqual([(c["at"], tone.college(c["aloud"])) for c in ALL if tone.college(c["aloud"])], [])

    def test_C019_shared_words_are_never_called_the_same_meaning(self):
        self.assertTrue(tone.sameness("These two verses mean the same."))
        self.assertEqual(tone.sameness('Paul says it is written: "the same thing".'), [])
        text = (ROOT / "docs/Hebrew_Book_of_Knowledge.txt").read_text(encoding="utf-8")
        ties = [line for line in text.splitlines() if re.match(r"(- )?(L|X|BR|N)-\d+ ", line)]
        self.assertGreater(len(ties), 1500)
        self.assertEqual([line[:120] for line in ties if tone.sameness(line)], [])

    def test_C017_no_verse_is_invented_and_no_number_is_wrong(self):
        found = claims_bench.run(self.db)
        self.assertGreaterEqual(found["asked"], 300)
        self.assertEqual((found["invented"], found["wrong"]), ([], []))


class Drawer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mine, self.db = mine(Path(self.tmp.name) / "mine.db"), connect(readonly=True)

    def tearDown(self):
        self.mine.close(), self.db.close(), self.tmp.cleanup()

    def test_C011_a_proposed_entry_wears_its_mark(self):
        made = packet.for_text(self.db, "Jesus wept because he was sad")
        number = drawer.put(self.mine, made | {"state": "checked"}, says="The word is used once.")
        self.assertEqual(drawer.put(self.mine, made), number)
        entry = drawer.get(self.mine, number)
        self.assertEqual(entry["state"], "proposed")
        self.assertIn("It waits for your yes", plain.text(entry))
        self.assertEqual([e["state"] for e in drawer.every(self.mine)], ["proposed"])
        self.assertEqual(self.db.execute("SELECT count(*) FROM claim WHERE claim = ?", (made["claim"],)).fetchone()[0], 0)
        with self.assertRaisesRegex(ValueError, "does not sneer"):
            drawer.put(self.mine, made | {"claim": "another"}, says="Only an idiot thinks so.")

    def test_C020_the_first_version_of_a_twice_corrected_entry_can_be_read(self):
        number = drawer.put(self.mine, packet.for_text(self.db, "Ruth 1:16"), says="first")
        history.change(self.mine, number, "says", "second", "a count was wrong")
        history.change(self.mine, number, "aloud", "plain", "had no line to say")
        history.change(self.mine, number, "says", "third", "a better word")
        old = history.versions(self.mine, number)
        self.assertEqual([v["says"] for v in old], ["first", "second", "second", "third"])
        self.assertEqual([v["why"] for v in old], ["first written", "a count was wrong", "had no line to say", "a better word"])
        self.assertEqual(drawer.get(self.mine, number)["says"], "third")
        with self.assertRaisesRegex(ValueError, "Say why"):
            history.change(self.mine, number, "says", "fourth", " ")

    def test_an_old_file_is_refused_in_words(self):
        with self.assertRaisesRegex(OldTables, "needs"):
            self.mine.execute("UPDATE schema_meta SET number = 99")
            mine(Path(self.tmp.name) / "mine.db")


if __name__ == "__main__":
    unittest.main()
