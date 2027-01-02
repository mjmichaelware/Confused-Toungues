"""The reading page: verses, lines, marks, chapters, names, places, uses, versions and links."""

import collections
import datetime
import json
import re
import tempfile
import time
import unittest
from pathlib import Path

from src.data.books import title
from src.data.load_english import ENGLISH, plain
from src.data.store import connect, mine
from src.learn import sound_out
from src.read import RECORDS, chapter, graded, keeper, lines, names_card, places_card, the_name, today, use_list, verse, versions
from src.serve import person, routes

BOOK = Path(__file__).resolve().parents[1] / "docs" / "Hebrew_Book_of_Knowledge.txt"


def printed(head):
    """The lines under each #### heading of the book that starts with one of these, by heading."""
    out, now = collections.defaultdict(list), None
    for line in BOOK.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            now = line[5:] if line.startswith("#### ") and head(line[5:]) else None
        elif now:
            out[now].append(line)
    return out


def as_printed(body):
    """A chapter's facts as the lines of the book, to prove that book and app agree."""
    tag = lambda t: f"{t['word']} {t['sound']} ({t['gloss']})"  # noqa: E731
    mostly = body["aramaic"] > .5
    out = [f"SIZE: {body['verses']} verses, {body['words']} words, {body['different']} different words, {body['long']:.1f} words a verse"
           + (f"; {100 * body['aramaic']:.0f}% Aramaic" if body["aramaic"] > .02 else "") + (f"; {body['names']:.0f}% names" if body["names"] >= 10 else ""),
           f"READING ORDER: {body['place']} of {body['of']}; " + ("the Hebrew lists do not cover Aramaic" if mostly else f"common words known {body['early']:.0f}% at 300, {body['later']:.0f}% at 800"),
           "VERBS: " + ", ".join(f"{name} {share:.0f}%" for name, share in body["shapes"]) + (f". MAIN REST: {body['rests'][0]} of {body['verses']} verses, {body['rests'][1]:.0f}% of the words before it" if body["rests"][0] else ""),
           "ITS OWN WORDS: " + ", ".join(f"{tag(t)} {t['times']}" for t in body["own"])]
    if body["only"]["count"]:
        out.append(f"FOUND NOWHERE ELSE: {body['only']['count']}; " + ", ".join(map(tag, body["only"]["words"])))
    return out


class Reading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = connect(readonly=True)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_B04_every_chapter_equals_the_books_page(self):
        book = printed(lambda head: re.search(r" \d+$", head))
        checked = 0
        for name, _, plane, sizes in chapter.books(self.db):
            for number in range(1, len(sizes) + 1) if plane == "hebrew" else ():
                body = chapter.about(self.db, name, number)
                ours, theirs = as_printed(body), book[body["title"]]
                self.assertEqual(ours, theirs[:len(ours)], body["title"])
                start = next((x for x in theirs if x.startswith("START WITH: ")), None)
                if start or body["start"]:
                    self.assertTrue(start.startswith(f"START WITH: {body['start']['title']} "), body["title"])
                checked += 1
        self.assertEqual(checked, 929)

    def test_B06_the_first_hundred_are_the_books(self):
        found = graded.verses(self.db)
        book = list(printed(lambda head: head.startswith("GR-")))
        self.assertEqual([title(v) for v, _ in found], [re.sub(r"^GR-\d+ |, .*", "", head) for head in book])
        self.assertTrue(all(len(new) <= 4 for _, new in found))
        self.assertEqual(len({v.rsplit(".", 1)[0] for v, _ in found}), 100)

    def verse(self, ref):
        return verse.verse(self.db, ref)

    def said_in_lines(self, ref, room):
        body = self.verse(ref)
        return [" ".join(body["words"][i - 1][2] for i in line) for line in lines.cut(body["rests"], room)]

    def test_B01_one_call_brings_a_whole_verse(self):
        refs = [r[0] for r in self.db.execute("SELECT id FROM verse ORDER BY place").fetchall()[::97]] + ["Esth.8.9"]
        slow = []
        for ref in refs:
            start = time.perf_counter()
            body = self.verse(ref)
            slow.append(time.perf_counter() - start)
            self.assertTrue(body["words"] and body["name"] and len(body["rests"]) == len(body["words"]), ref)
            self.assertTrue(all(len(w) == 6 and len(body["grammar"][w[5]]) == 2 for w in body["words"]), ref)
        self.assertLess(sorted(slow)[len(slow) * 95 // 100], .02)
        self.assertIsNone(self.verse("Gen.99.1"))

    def test_B02_lines_end_where_a_reader_breathes(self):
        self.assertEqual(self.said_in_lines("Gen.1.1", 30), ["bereshit bara elohim", "et hashamayim veet haarets"])
        self.assertEqual(len(self.said_in_lines("Gen.1.1", 40)), 1)
        self.assertEqual(self.said_in_lines("John.1.1", 30)[0], "en arche en ho logos")
        for ref in ("Esth.8.9", "Josh.12.14", "Gen.22.2"):  # a narrower page never joins what a wider one parts
            wide, narrow = (lines.cut(self.verse(ref)["rests"], room) for room in (40, 20))
            self.assertLessEqual({line[-1] for line in wide}, {line[-1] for line in narrow}, ref)

    def test_B03_songs_in_halves_and_the_tale_of_job_in_prose(self):
        self.assertEqual(self.said_in_lines("Ps.23.1", 200), ["mizmor ledavid", "YHWH roi lo echsar"])
        self.assertEqual([("half" in self.verse(ref)) for ref in ("Ps.23.1", "Prov.1.2", "Job.3.3", "Job.1.1", "Job.2.3", "Job.42.10")], [True, True, True, False, False, False])

    def test_B05_an_order_with_no_ties(self):
        places = [r[0] for r in self.db.execute("SELECT place FROM path ORDER BY place")]
        self.assertEqual(places, list(range(1, 930)))

    def test_B07_what_is_read_but_not_written(self):
        note, = self.verse("Ruth.3.5")["margin"]
        self.assertEqual((note["at"], note["words"], note["sound"], note["line"]), (5, 0, "elay", "Read aloud, but not written in the text."))
        self.assertEqual(self.verse("Jer.38.16")["margin"][0]["line"], "Written in the text, but passed over when it is read aloud.")
        self.assertNotIn("margin", self.verse("Gen.2.4"))  # the Name is always read another way, and no margin says so

    def test_B08_aramaic_is_marked(self):
        self.assertIs(self.verse("Jer.10.11")["aramaic"], True)
        self.assertEqual(self.verse("Gen.31.47")["aramaic"], [4, 5])
        self.assertNotIn("aramaic", self.verse("Jer.10.12"))
        self.assertEqual({r[0] for r in self.db.execute("SELECT DISTINCT book FROM verse WHERE plane = 'aramaic'")}, {"Ezra", "Dan", "Jer"})

    def test_B09_a_gap_after_each_day(self):
        days = [v["id"] for v in chapter.chapter(self.db, "Gen", 1)["verses"] if "gaps" in v]
        self.assertEqual(days, [f"Gen.1.{n}" for n in (5, 8, 13, 19, 23, 31)])

    def test_B10_both_numbers_of_a_psalm(self):
        self.assertEqual(self.verse("Ps.51.3")["number"], "51:1 in English.")
        self.assertEqual([self.verse(f"Ps.51.{n}")["number"] for n in (1, 2)], ["This is the title. English Bibles print it with no number."] * 2)
        self.assertNotIn("number", self.verse("Ps.23.1"))
        self.assertEqual(self.verse("Mal.3.19")["number"], "4:1 in English.")

    def test_B11_three_ways_to_say_the_name(self):
        with tempfile.TemporaryDirectory() as folder, mine(f"{folder}/mine.db") as own:
            self.assertEqual(the_name.get(own), "")
            spoken = []
            for choice, said in (("lord", "Adonai"), ("name", "HaShem"), ("sound", "Yahweh")):
                the_name.put(own, choice)
                self.assertEqual(the_name.get(own), choice)
                got = sound_out.verse(self.db, "Ps.23.1", choice, lambda text: spoken.append(text) or True)
                self.assertIn(said, got["sound"])
                self.assertNotIn("YHWH", got["sound"])
            self.assertEqual(len(set(spoken)), 3)
            self.assertRaises(ValueError, the_name.put, own, "best")
            self.assertIn("Elohim", sound_out.verse(self.db, "Ezek.2.4", "lord", lambda _: True)["sound"])  # the vowels of Elohim, beside the word Adonai
        about = " ".join(c[3] for c in the_name.CHOICES.values()).lower()
        self.assertFalse({"best", "correct", "right", "should", "recommended"} & set(re.findall("[a-z]+", about)))
        page = (Path(__file__).resolve().parents[1] / "web" / "js" / "the_name.js").read_text(encoding="utf-8")
        for key, (word, as_god, _, line) in the_name.CHOICES.items():  # the page and the voice hold one table
            self.assertIn(f'{key}: ["{word}", "{as_god}", "{line}"]', page)

    def test_B12_a_name_says_what_the_text_says(self):
        jacob = names_card.card(self.db, "H3290")
        self.assertEqual((jacob["told"]["title"], jacob["told"]["by"][0]["gloss"]), ("Genesis 25:26", "heels"))
        self.assertIsNone(names_card.card(self.db, "H1254"))
        told = json.loads((Path(names_card.__file__).with_name("names.json")).read_text(encoding="utf-8"))
        for row in told:  # every explanation is a verse that holds the name or its partner, and the words it plays on
            held = {f"{language}{n}" for language, n in self.db.execute("SELECT language, lemma FROM use WHERE verse = ?", (row["verse"],))}
            self.assertTrue(set(row["by"]) <= held, row)
        unexplained = names_card.card(self.db, "H1035")
        self.assertIsNone(unexplained["told"])
        self.assertIn("house of bread", unexplained["dictionary"])

    def test_B13_a_place_nobody_has_found_says_so(self):
        eden, = [p for p in places_card.card(self.db, "H5731") if p["kind"] == "garden"]
        self.assertEqual((eden["known"], eden["line"]), (False, "Unknown. Nobody has found it."))
        self.assertTrue(all(s["sure"] < 50 for s in eden["spots"]))
        bethlehem = next(p for p in places_card.card(self.db, "H1035") if "Ruth.1.1" in p["verses"])
        self.assertEqual((bethlehem["line"], bethlehem["spots"][0]["from"]), ("Nearly everyone agrees on this spot.", "8 km south of Jerusalem"))
        for r in self.db.execute("SELECT DISTINCT language, lemma FROM place_at"):
            for place in places_card.card(self.db, f"{r['language']}{r['lemma']}"):
                sure = place["spots"][0]["sure"] if place["spots"] else 0
                self.assertEqual(place["line"].startswith("Nearly everyone"), place["known"] and sure >= 90, place["name"])
                self.assertEqual(bool(place["marks"]), place["known"])

    def test_B14_as_many_rows_as_uses(self):
        for code in ("H1254", "H6763", "H2617", "G509", "G4102", "H7225", "H3068"):
            count, = self.db.execute("SELECT count FROM lemma WHERE language = ? AND number = ?", (code[0], int(code[1:]))).fetchone()
            for order in ("book", "form"):
                rows, at = [], 0
                while at < min(count, 400):
                    page = use_list.page(self.db, code, order, at)
                    self.assertEqual((page["count"], sum(n for _, n in page["groups"])), (count, count), code)
                    self.assertLessEqual(len(page["rows"]), use_list.PAGE)
                    rows += [(r["verse"], r["at"]) for r in page["rows"]]
                    at += use_list.PAGE
                self.assertEqual(len(rows), min(count, 100 * -(-min(count, 400) // 100)), code)
            self.assertIsNone(use_list.page(self.db, code, "book", count))
        first = use_list.page(self.db, "H1254")
        self.assertEqual([r["title"] for r in first["rows"][:3]], ["Genesis 1:1", "Genesis 1:21", "Genesis 1:27"])

    def test_B15_only_god_creates_where_the_source_names_a_doer(self):
        rows = [r for r in use_list.every(self.db, "H1254") if r["form"].startswith("qal ")]
        god = {"God", "Yahweh", "Lord", "holy", "holy one", "who", "one"}
        named = [r for r in rows if r["doer"] != use_list.SILENT]
        self.assertEqual(len(rows), 38)
        self.assertEqual({r["verse"] for r in rows} - {r["verse"] for r in named}, {"Eccl.12.1", "Amos.4.13"})
        self.assertTrue(all(r["doer"] in god for r in named), {r["doer"] for r in named} - god)
        body = use_list.page(self.db, "H1254", "doer")
        self.assertEqual(body["silent"], sum(r["doer"] == use_list.SILENT for r in use_list.every(self.db, "H1254")))  # the gaps are counted aloud
        self.assertEqual(body["groups"][-1][0], use_list.SILENT)

    def test_B15_the_doer_of_a_causing_verb_is_the_one_who_causes_it(self):
        """The source writes the one it is done to where other verbs have their doer. Checked by eye against the Hebrew."""
        known = {("H5221", "Exod.12.12"): "Yahweh", ("H5221", "Exod.12.29"): "Yahweh", ("H5221", "1Sam.17.49"): "David", ("H914", "Gen.1.4"): "God", ("H914", "Deut.4.41"): "Moses", ("H914", "Deut.10.8"): "Yahweh",
                 ("H3318", "Exod.20.2"): "Yahweh", ("H4191", "1Sam.17.50"): "David", ("H7725", "Gen.14.16"): "Abram", ("H935", "Gen.2.19"): "Yahweh", ("H2142", "Gen.40.14"): "chief"}
        for (code, ref), who in known.items():
            self.assertIn(who, [r["doer"] for r in use_list.every(self.db, code) if r["verse"] == ref], (code, ref))

    def test_B16_five_versions_and_where_they_part(self):
        beside = versions.beside(self.db, "Gen.2.22")
        self.assertEqual([v["code"] for v in beside], list(ENGLISH))
        self.assertEqual(beside[0]["name"], "King James")
        marked = {v["code"]: [plain(v["text"]).split()[i].strip(",.;:") for i in v["parts"]] for v in beside}
        self.assertIn("bone", marked["bbe"])
        self.assertNotIn("rib", marked["kjv"])
        for r in self.db.execute("SELECT text FROM version WHERE plane != 'latin'"):  # the page splits a text the same way the marks were counted
            self.assertEqual(len(plain(r["text"]).split()), len(r["text"].split()), r["text"])

    def test_B17_greek_beside(self):
        again, = [g for g in self.verse("John.3.3")["greek"] if g["note"]]
        self.assertEqual(again["sound"], "anothen")
        self.assertTrue({"above", "again"} <= set(re.findall("[a-z]+", again["note"].lower())))
        self.assertIn("pleura", [g["sound"] for g in self.verse("Gen.2.22")["greek"]])
        self.assertTrue(all(not g["note"] for g in self.verse("Isa.53.1")["greek"]))  # a note on one verse is not pinned to another

    def test_B18_the_strongest_ties_with_their_proof(self):
        body = self.verse("Isa.53.1")
        first = body["links"][0]
        self.assertEqual((first["title"], [w["sound"] for w in first["shared"]]), ("John 12:38", ["brachion", "akoe", "apokalypto"]))
        self.assertRegex(first["odds"], r"^About one in \d+ of these is luck\.$")
        busy = self.verse("Lev.14.10")
        for ref in ("Isa.53.1", "Gen.1.1", "Ps.18.3", "Lev.14.10"):
            body = self.verse(ref)
            self.assertLessEqual(len(body["links"]), 3)
            others = [link["verse"] for link in body["links"]] + [v for v, _ in body["more"]]
            self.assertEqual(len(others), len(set(others)))
            bits = [link["bits"] for link in body["links"]]
            self.assertEqual(bits, sorted(bits, reverse=True))
        self.assertTrue(busy["links"])

    def test_B19_back_where_you_left(self):
        with tempfile.TemporaryDirectory() as folder:
            with mine(f"{folder}/mine.db") as own:
                self.assertEqual(keeper.get(own)["place"], "")
                for name, value in (("place", "Gen.22.4"), ("size", "3"), ("light", "paper"), ("name", "name")):
                    person.CHANGE["page"](self.db, own, {"name": name, "value": value}, None)
                person.CHANGE["switch"](self.db, own, {"name": "glosses", "on": False}, None)
            with mine(f"{folder}/mine.db") as own:  # closed, and opened again
                body = person.READ["kept"](self.db, own, {}, None)
                self.assertEqual([body[k] for k in ("place", "size", "light", "name")], ["Gen.22.4", "3", "paper", "name"])
                self.assertEqual(body["help"], {"letters": True, "glosses": False, "vowels": True})
                for bad in ({"name": "size", "value": "9"}, {"name": "score", "value": "9"}):
                    self.assertRaises(ValueError, person.CHANGE["page"], self.db, own, bad, None)
                self.assertRaises(routes.NotHere, person.CHANGE["page"], self.db, own, {"name": "place", "value": "Gen.99.1"}, None)

    def test_B29_one_verse_you_can_nearly_read(self):
        with tempfile.TemporaryDirectory() as folder, mine(f"{folder}/mine.db") as own:
            order = [v for v, _ in graded.verses(self.db)]
            for n in range(3):
                body = today.verse(self.db, own)
                self.assertEqual(body["verse"], order[n])
                self.assertLessEqual(len(body["new"]), 4)
                person.CHANGE["read"](self.db, own, {"verse": body["verse"]}, datetime.date(2027, 1, 2))
            self.assertNotIn(today.verse(self.db, own)["verse"], order[:3])

    def test_B30_each_address_opens(self):
        names = {"chapter": "Gen.22", "about": "Gen.22", "verse": "Gen.22.1", "uses": "doer.0.H1254", "card": "H1254", "exhibit": "nun"}
        self.assertEqual(set(names), set(RECORDS))
        for kind, name in names.items():
            self.assertTrue(routes.record(self.db, f"{kind}/{name}.json"), kind)
            for bad in ("", "x", "Gen.0", "book.0.H0", "../about"):
                self.assertRaises(routes.NotHere, routes.record, self.db, f"{kind}/{bad}.json")
        for address in ({"verse": "Gen.22"}, {"verse": "Gen.22.1"}, {"chapter": "Gen.22"}, {"uses": "H1254"}):  # and each reads with scripts off
            page = routes.first(self.db, address).decode()
            self.assertNotIn("What the words say</h1>", page, address)
            self.assertIn('<bdi lang="he"', page.replace('<p lang="he"', '<bdi lang="he"'), address)

    def test_records_stay_small(self):
        sizes = {n: len(routes.as_json(chapter.chapter(self.db, *n))) for n in (("Ps", 119), ("1Kgs", 8), ("Deut", 28), ("Num", 7), ("Luke", 1))}
        self.assertLess(max(sizes.values()), 200_000, sizes)
