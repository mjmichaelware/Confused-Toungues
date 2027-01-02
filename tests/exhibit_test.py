"""The exhibits: every count in them is counted again here in another way, and what each one must show is there."""

import json
import re
import unittest
from pathlib import Path

from src.data.store import connect
from src.lex import loss
from src.read import exhibit
from src.serve import readable, routes

WEB = Path(__file__).resolve().parents[1] / "web"
NAMES = [at.stem for at in (WEB / "exhibits").glob("*.json")]


class Exhibits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = connect(readonly=True)
        cls.held = {}

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def see(self, name):
        if name not in self.held:
            self.held[name] = exhibit.get(self.db, name)
        return self.held[name]

    def parts(self, name, kind):
        return [b for b in self.see(name)["show"] if b["kind"] == kind]

    def places(self, number, inside=""):
        """(verse, place in it) of every use of a Hebrew word."""
        return [tuple(r) for r in self.db.execute("SELECT verse, position FROM use WHERE language = 'H' AND lemma = ? AND verse LIKE ? ORDER BY verse, position", (number, f"{inside}%"))]

    def verses(self, name):
        return [v for b in self.see(name)["show"] if b["kind"] == "verses" for v in b["verses"]]

    def lit(self, verse):
        return {f"{verse['language']}{verse['words'][i][3]}" for i, _ in verse["lit"]}

    def said(self, name):
        text = lambda piece: piece if isinstance(piece, str) else " ".join(piece[2:])  # noqa: E731
        body = self.see(name)
        return " ".join("".join(map(text, line)) for line in [*body["say"], body["not"]])

    def groups(self, name, number):
        """Every use once, in groups that all have verses."""
        block = self.parts(name, "groups")[0]
        self.assertTrue(all(g["rows"] for g in block["groups"]))
        shown = [r["verse"] for g in block["groups"] for r in g["rows"]]
        self.assertEqual(block["count"], len(self.places(number)))
        self.assertEqual(len(shown) + block["rest"], block["count"])
        return block, shown

    def test_E01_all_41_sides(self):
        block, shown = self.groups("tsela", 6763)
        self.assertEqual((block["count"], block["rest"]), (41, 0))
        self.assertEqual(sorted(shown), sorted(v for v, _ in self.places(6763)))
        self.assertEqual(sum(v.startswith("Exod.") for v in shown), 19)
        self.assertEqual([v for v in shown if v.startswith("Gen.")], ["Gen.2.21", "Gen.2.22"])

    def test_E02_the_three_places_of_longing(self):
        shown = self.verses("longing")
        self.assertEqual([v["verse"] for v in shown], ["Gen.3.16", "Gen.4.7", "Song.7.11"])
        self.assertEqual(sorted(v for v, _ in self.places(8669)), sorted(v["verse"] for v in shown))
        self.assertEqual([self.lit(v) for v in shown], [{"H8669", "H4910"}, {"H8669", "H4910"}, {"H8669"}])

    def test_E03_one_pair_three_verses(self):
        shown = self.verses("tohu")
        self.assertEqual({v["verse"] for v in shown}, {v for v, _ in self.places(922)})
        self.assertTrue(all({"H8414", "H922"} <= self.lit(v) for v in shown))

    def test_E04_every_dividing(self):
        block, shown = self.groups("badal", 914)
        self.assertEqual(block["rest"], 0)
        self.assertEqual(sorted(shown), sorted(v for v, _ in self.places(914)))
        self.assertIn("It does not call the dark bad", self.said("badal"))

    def test_E05_one_verse_holds_three_words_for_wrong(self):
        found = [v for v in self.verses("sins") if v["verse"] == "Exod.34.7"]
        self.assertEqual(len({k for _, k in found[0]["lit"]}), 3)
        self.assertTrue({"H5771", "H6588"} <= self.lit(found[0]))
        self.assertTrue(self.parts("sins", "river")[0]["body"]["uses"] > 500)

    def test_E06_what_a_soul_does(self):
        block, shown = self.groups("nefesh", 5315)
        self.assertGreaterEqual(len(block["groups"]), 5)
        self.assertEqual(set(shown) - {v for v, _ in self.places(5315)}, set())

    def test_E07_wind_breath_and_spirit_in_one_verse(self):
        block = self.parts("ruach", "versions")[0]
        self.assertEqual((block["verse"]["verse"], len(block["senses"])), ("Ezek.37.9", 3))
        self.assertEqual({k for row in block["rows"] for _, k in row["bits"] if k is not None}, {0, 1, 2})
        for row in block["rows"]:  # no word of any translation is lost by coloring it
            at = self.db.execute("SELECT text FROM version WHERE verse = 'Ezek.37.9' AND text = ?", ("".join(text for text, _ in row["bits"]),)).fetchone()
            self.assertIsNotNone(at, row["name"])

    def test_E08_the_name_beside_the_word(self):
        self.assertGreaterEqual(len(self.parts("hevel", "versions")[0]["rows"]), 5)
        lit = [self.lit(v) for v in self.verses("hevel")]
        self.assertTrue(any("H1893" in x for x in lit) and any("H1892" in x for x in lit))

    def test_E09_streams_of_chesed(self):
        block, shown = self.groups("chesed", 2617)
        self.assertIn("Ruth.3.10", shown)
        self.assertEqual(self.parts("chesed", "river")[0]["body"]["uses"], block["count"])

    def test_E10_how_often_hearing_is_obeying(self):
        block = self.parts("shema", "share")[0]
        kjv = [r[0].lower() for r in self.db.execute("SELECT t.text FROM verse v JOIN version t ON t.plane = 'kjv' AND t.verse = v.english_id WHERE EXISTS (SELECT 1 FROM piece p WHERE p.verse = v.id AND p.lemma = 8085)")]
        obey = sum(bool({"obey", "obeyed", "obeyeth", "obeyedst", "obeying", "obedient", "obedience"} & set(re.findall("[a-z]+", text))) for text in kjv)
        rows = dict(map(tuple, block["rows"]))
        self.assertEqual((rows["obey"], sum(rows.values()), block["total"]), (obey, len(kjv), len(kjv)))
        self.assertGreater(rows["hear"], rows["obey"] + rows["hearken"])

    def test_E11_one_letter_apart(self):
        for pair in self.parts("pun", "letters")[0]["pairs"]:
            spelled = [[letter for letter, _ in word["letters"]] for word in pair]
            self.assertEqual(sum(a != b for a, b in zip(*spelled, strict=True)), 1)
            self.assertTrue(all(word["sound"] and word["gloss"] for word in pair))  # it works with the sound off

    def test_E12_a_seam_between_chapters(self):
        block = self.parts("arum", "verses")[0]
        self.assertEqual((block["lay"], [v["verse"] for v in block["verses"]]), ("seam", ["Gen.2.25", "Gen.3.1"]))
        self.assertEqual([self.lit(v) for v in block["verses"]], [{"H6174"}, {"H6175"}])

    def test_E13_every_doer_and_no_angel(self):
        rows = {name: n for name, n in self.parts("passover", "counted")[0]["rows"]}
        self.assertEqual(list(rows.values()), [len(self.places(4397, "Exod.12.")), 2, len(self.places(4397))])
        self.assertEqual(list(rows.values())[0], 0)
        block = self.parts("passover", "doers")[0]
        self.assertEqual([v["verse"] for v in block["verses"]], ["Exod.12.12", "Exod.12.13", "Exod.12.23", "Exod.12.27", "Exod.12.29"])
        for v in block["verses"]:
            verbs = {at - 1 for (at,) in self.db.execute("SELECT position FROM piece WHERE verse = ? AND kind = 'verb'", (v["verse"],))}
            self.assertEqual({at for at, *_ in v["verbs"]} - verbs, set())
            self.assertTrue(all(who for *_, who in v["verbs"]))

    def test_E14_where_ten_and_thirty_are_both_right(self):
        block = self.parts("sea", "bowl")[0]
        held, (_, rows) = block["held"], block["table"]
        self.assertEqual((held["across"], held["around"], held["from"], held["to"]), (10, 30, 9.5, 10.5))
        for width, around, a, b in rows:
            self.assertEqual((f"{float(width) * 3.141592653589793:.2f}", str(round(float(width) + 1e-9)), str(round(float(around)))), (around, a, b))
        self.assertTrue({"30", "31"} <= {row[3] for row in rows})

    def test_E15_what_differs_is_named(self):
        rows = self.parts("throne", "matched")[0]["rows"]
        self.assertTrue(any(r["same"] for r in rows) and any(not r["same"] for r in rows))
        self.assertTrue(any("face" in r["name"].lower() and not r["same"] for r in rows), [r["name"] for r in rows])
        for r in rows:
            self.assertEqual([s["verse"].split(".")[0] for s in r["sides"]], ["Ezek", "Rev"])

    def test_E16_three_texts_no_comment(self):
        self.assertEqual({v["verse"].rsplit(".", 1)[0] for v in self.verses("river47")}, {"Gen.2", "Ezek.47", "Rev.22"})
        self.assertNotIn("predict", self.said("river47"))

    def test_E17_the_sizes_used_are_named(self):
        small, large = (self.parts("reed", "cities")[0]["held"][k] for k in ("small", "large"))
        self.assertAlmostEqual(small["km"], 4500 * .52 / 1000, 2)
        self.assertAlmostEqual(large["km"], 12000 * .185, 2)
        self.assertRegex(json.dumps(self.parts("reed", "cities")[0]["table"]), r"52 cm.*185 m")
        best = self.db.execute("SELECT verse_a, verse_b FROM link WHERE verse_a LIKE 'Ezek.%' AND verse_b LIKE 'Rev.%' ORDER BY bits DESC LIMIT 1").fetchone()
        self.assertEqual(tuple(best), ("Ezek.40.5", "Rev.21.16"))

    def test_E18_heard_and_then_seen(self):
        block = self.parts("lamb", "verses")[0]
        self.assertEqual((block["lay"], [v["verse"] for v in block["verses"]], bool(block["turn"])), ("turns", ["Rev.5.5", "Rev.5.6"], True))

    def test_E19_says_how_it_was_found(self):
        self.assertIn("Found by phrase", json.dumps(self.parts("human", "told")))
        self.assertEqual([v["verse"] for v in self.verses("human")], ["Ezek.2.1", "Dan.7.13", "Mark.14.62"])
        straight = self.db.execute("SELECT count(*) FROM link WHERE verse_a IN ('Dan.7.13', 'Mark.14.62') AND verse_b IN ('Dan.7.13', 'Mark.14.62')").fetchone()[0]
        self.assertEqual(straight, 0)  # the page says that the links do not join them

    def test_E20_both_readings_in_their_own_words(self):
        told = self.parts("almah", "told")[0]["rows"]
        self.assertGreaterEqual(len(told), 2)
        self.assertEqual([v["language"] for v in self.verses("almah")[:3]], ["H", "G", "G"])
        self.assertIn("Isa.7.16", [v["verse"] for v in self.verses("almah")])

    def test_E21_the_copies_are_listed(self):
        self.assertIn("The copies", [name for name, _ in self.parts("lion", "told")[0]["rows"]])
        self.assertIn("does not say which one is right", self.said("lion"))

    def test_E22_moses_or_manasseh(self):
        block = self.parts("nun", "hand")[0]
        self.assertEqual("".join(x for i, x in enumerate(block["letters"]) if i != block["at"]), block["other"])
        self.assertEqual((block["do"], "".join(block["letters"]), block["other"]), ("lift", "מנשה", "משה"))

    def test_E23_who_moved_david(self):
        block = self.parts("census", "compare")[0]
        chosen = [{f"H{block[side]['words'][at - 1][3]}" for at in places} for side, places in zip("ab", block["who"])]
        self.assertIn("H3068", chosen[0])
        self.assertEqual(chosen[1], {"H7854"})
        for side, k in (("a", 1), ("b", 2)):  # laid over each other, no word is lost
            self.assertEqual([i for row in block["rows"] for i in row[k]], list(range(len(block[side]["words"]))))

    def test_E24_four_words_the_same(self):
        block = self.parts("fool", "compare")[0]
        codes = lambda side, k: [[block[side]["words"][i][3] for i in row[k]] for row in block["rows"] if row[0]]  # noqa: E731
        self.assertEqual(codes("a", 1), codes("b", 2))
        self.assertEqual(sum(map(len, codes("a", 1))), 4)

    def test_E25_the_same_three_greek_words(self):
        rom, jas = (next(v for v in self.verses("works") if v["verse"] == ref) for ref in ("Rom.3.28", "Jas.2.24"))
        self.assertEqual(self.lit(rom), self.lit(jas))
        self.assertEqual(len(self.lit(rom)), 3)
        for p in self.parts("works", "years")[0]["points"]:
            text = self.db.execute("SELECT text FROM version WHERE plane = 'kjv' AND verse = ?", (p["verse"],)).fetchone()[0].lower()
            spelled = {75: "seventy and five years", 86: "fourscore and six years", 99: "ninety years old and nine", 100: "hundred years old"}
            self.assertEqual(bool(re.search("years old", text)), p["age"] is not None, text)
            if p["age"]:
                self.assertIn(spelled[p["age"]], text)

    def test_E26_a_tree_of_twos(self):
        leaves = lambda t: [t] if isinstance(t, int) else leaves(t[0]) + leaves(t[1])  # noqa: E731
        for block in self.parts("accents", "fold"):
            self.assertEqual(leaves(block["tree"]), list(range(1, len(block["verse"]["words"]) + 1)))

    def test_E27_luck_always_beside_real(self):
        rows = self.parts("mirrors", "bars")[0]["rows"]
        self.assertTrue(all(r["real"] and r["luck"] for r in rows))
        block = self.parts("mirrors", "returns")[0]
        self.assertEqual((len(block["step"]), len(block["turned"])), (10, 10))
        for name, turned in (("step", False), ("turned", True)):
            for v in block[name]:
                order = [v["words"][i][3] for i, _ in sorted(v["lit"])]
                half = len(order) // 2
                self.assertEqual(order[:half], order[half:][::-1] if turned else order[half:], v["verse"])
                self.assertGreaterEqual(half, 3)

    def test_E28_most_lost_first(self):
        rows = self.parts("lost", "lost")[0]["rows"]
        total = [r["greek"] + r["english"] for r in rows]
        self.assertEqual(total, sorted(total, reverse=True))
        every = [f"H{number}" for number, _ in loss.worst(self.db)]
        self.assertEqual([r["word"] for r in rows], every[:len(rows)])
        for r in rows:
            self.assertGreaterEqual(len(self.places(int(r["word"][1:]))), 15)
            self.assertTrue(routes.RECORDS["river"](self.db, r["word"])["uses"])

    def test_E29_seven_days(self):
        rows = self.parts("week", "claims")[0]["rows"]
        self.assertEqual([r["day"] for r in rows], ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"])
        self.assertEqual(len({r["number"] for r in rows}), 7)
        for r in rows:
            self.assertEqual(self.db.execute("SELECT claim FROM claim WHERE number = ?", (r["number"],)).fetchone()[0], r["claim"])

    def test_E30_one_frame_for_all(self):
        listed = exhibit.listing(self.db)
        self.assertEqual(sorted(name for name, *_ in listed), sorted(NAMES))
        self.assertEqual(len(listed), 29)
        for at, (name, title, line) in enumerate(listed):
            body, given = self.see(name), json.loads((WEB / "exhibits" / f"{name}.json").read_text(encoding="utf-8"))
            self.assertEqual((given["number"], body["title"]), (at + 1, title))
            self.assertTrue(line and body["say"] and body["show"] and body["not"] and body["source"] and body["go"], name)
            self.assertLess(len(routes.as_json(body)), 60_000, name)
            self.assertNotRegex(json.dumps(body, ensure_ascii=False), r"\{[A-Za-z]+[:\d]", name)  # no mark was left unfilled
            for block in body["show"]:
                heads, rows = block["table"]
                self.assertTrue(rows, (name, block["kind"]))
                self.assertEqual({len(row) for row in rows}, {len(heads)}, (name, block["kind"]))
            for _, to in body["go"]:
                if to.startswith("?") and to != "?ask=":
                    self.assertIn("<h1", self.page(to), (name, to))

    def page(self, address):
        kind, _, value = address[1:].partition("&")[0].partition("=")
        return readable.page(self.db, {kind: value}, routes.RECORDS | routes.LISTS)[1]

    def test_E30_reads_with_scripts_off(self):
        for name in NAMES:
            text = self.page(f"?exhibit={name}")
            self.assertIn("What this does not say", text)
            self.assertIn("<table>", text)
        self.assertEqual(self.page("?exhibit=all").count("?exhibit="), 29)


if __name__ == "__main__":
    unittest.main()
