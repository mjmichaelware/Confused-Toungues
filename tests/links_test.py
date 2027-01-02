"""Track K and the twelve axes: every kind of link, and beside each what luck makes. Run python3 -m src.link first."""

import contextlib
import json
import math
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.data.fetch import home
from src.data.store import connect
from src.link import __main__ as command
from src.link import bridge, chance, cross, keep, marker, mirror, phrase, score, sense, sets, sort, tension, tiles, versions
from src.link.axes import index

ROOT = Path(__file__).resolve().parents[1]
DB = connect(readonly=True)
HEBREW = sets.hebrew(DB)
OLD, NEW = sets.greek(DB)
FINDER = bridge.Finder(DB)
NUMBERS = chance.numbers()
LINKS = home() / "links"
MEASURED, MEASURED_LINKS = (json.loads((ROOT / "book" / f).read_text(encoding="utf-8")) for f in ("measured.json", "measured_links.json"))


def links(where, *args):
    return [dict(r) for r in DB.execute(f"SELECT * FROM link WHERE {where}", args)]


class Rare(unittest.TestCase):
    def test_K01_a_verse_is_a_set_of_telling_words(self):
        self.assertEqual(HEBREW.sets[HEBREW.place["Gen.1.1"]], {7225, 1254, 430, 8064, 776} if 430 in HEBREW.sets[0] else {7225, 1254, 8064, 776})
        aramaic = {r[0] for r in DB.execute("SELECT id FROM verse WHERE plane = 'aramaic'")}
        self.assertEqual(len(aramaic), 268)
        self.assertFalse(any(HEBREW.sets[HEBREW.place[v]] for v in aramaic))
        self.assertEqual(len(HEBREW.refs), 23213)
        names = {r[0] for r in DB.execute("SELECT number FROM lemma WHERE language = 'H' AND name = 1")}
        self.assertFalse(any(words & names for words in HEBREW.sets))

    def test_K02_a_word_leads_to_its_verses(self):
        posts = HEBREW.postings()
        self.assertEqual([HEBREW.refs[i] for i in posts[8669]], ["Gen.3.16", "Gen.4.7", "Song.7.11"])
        self.assertTrue(all(places == sorted(set(places)) for places in posts.values()))
        self.assertEqual(max(len(posts[w]) for w in score.telling(HEBREW)), 60)

    def test_K03_rarer_words_say_more(self):
        self.assertAlmostEqual(score.bits(3, 23213), 25.8, 1)
        self.assertGreater(score.bits(2, 23213), score.bits(60, 23213))
        once = {w for w, places in HEBREW.postings().items() if len(places) == 1}
        self.assertTrue(once)
        self.assertFalse(once & score.telling(HEBREW))

    def test_K04_pairs_by_shared_words(self):
        small = sets.Verses(["Gen.1.1", "Gen.1.2", "Gen.1.3"], [{1, 2, 3}, {1, 2}, {2, 9}])
        two, three = 2 * math.log2(3 / 2), 0.0
        found = {(a, b): (k, round(t, 6)) for a, b, k, t in score.pairs(small)}
        self.assertEqual(found, {(0, 1): (2, round(two + three, 6)), (0, 2): (1, 0.0), (1, 2): (1, 0.0)})
        self.assertEqual(NUMBERS["hebrew"]["real"], MEASURED["links"]["no_names"]["real"])
        self.assertEqual(NUMBERS["hebrew"]["real"][1], 15746)


class Luck(unittest.TestCase):
    def test_K05_dealing_keeps_every_size_and_count(self):
        dealt = chance.deal(HEBREW, 7)
        self.assertEqual([len(s) for s in dealt.sets], [len(s) for s in HEBREW.sets])
        self.assertEqual(dealt.counts(), HEBREW.counts())
        start, end = HEBREW.books()[0]
        self.assertEqual(sets.Verses([], dealt.sets[start:end]).counts(), sets.Verses([], HEBREW.sets[start:end]).counts())
        self.assertNotEqual(dealt.sets, HEBREW.sets)
        self.assertEqual(dealt.sets, chance.deal(HEBREW, 7).sets)

    def test_K06_ranges_match_the_book(self):
        mine, book = NUMBERS["hebrew"]["shuffled"], MEASURED["links"]["no_names"]["inside_book"]
        self.assertEqual(NUMBERS["hebrew"]["runs"], 20)
        for name, (low, mean, high), (book_low, book_mean, book_high) in zip(NUMBERS["hebrew"]["columns"], mine, book):
            self.assertTrue(low <= book_high and book_low <= high, f"{name}: {low} to {high}, and the book has {book_low} to {book_high}")
            self.assertTrue(low <= mean <= high, name)
        one = chance.tally(chance.deal(HEBREW, 0))
        self.assertTrue(all(low <= k <= high for k, (low, _, high) in zip(one, mine)))

    def test_K07_odds_in_words(self):
        self.assertEqual(chance.odds(15746, 937.3), "About one in 17 of these is luck.")
        self.assertIn("fewer than one in", chance.odds(137, 0))
        self.assertNotIn("never", chance.odds(137, 0))
        self.assertIn("as many", chance.odds(100, 90))
        kinds = {("across" if (a.split(".")[0] in old) != (b.split(".")[0] in old) else language, plane) for old in [{r.split(".")[0] for r in OLD.refs}]
                 for a, b, plane, language in DB.execute("SELECT verse_a, verse_b, plane, language FROM link")}
        for language, plane in kinds:
            self.assertTrue(chance.label(NUMBERS["lines"][f"{plane} {language}"], 36.0).endswith("."), (language, plane))


class Across(unittest.TestCase):
    def test_K08_numbers_and_small_words_never_prove(self):
        used = {code for r in links("plane = 'verse' AND language = 'G'") for code in json.loads(r["shared"])}
        for number in (1501, 4002, 1427, 2532, 3588, 846):  # twenty, five, twelve, and, the, he
            self.assertNotIn(f"G{number}", used)
            self.assertFalse(any(number in s for s in OLD.sets) or any(number in s for s in NEW.sets))

    def test_K09_isaiah_61_and_luke_4_come_first(self):
        found = max(cross.pairs(OLD, NEW), key=lambda r: r[3])
        self.assertEqual((OLD.refs[found[0]], NEW.refs[found[1]]), ("Isa.61.1", "Luke.4.18"))
        telling = cross.worth(OLD, NEW)
        self.assertTrue(all(len(a) <= 300 and len(b) <= 150 for a, b, _ in telling.values()))
        a, b = OLD.sets[found[0]], NEW.sets[found[1]]
        self.assertAlmostEqual(found[3], sum(telling[w][2] for w in a & b if w in telling), 6)

    def test_K10_cross_links_have_their_own_ground(self):
        for cut, row in MEASURED_LINKS["across"].items():
            self.assertEqual(NUMBERS["across"][cut]["real"], row["real"], cut)
            self.assertLess(abs(NUMBERS["across"][cut]["shuffled"] - row["shuffled"]), 4 * math.sqrt(row["shuffled"] + 1), cut)
        self.assertEqual(NUMBERS["across"]["45"]["runs"], 3)


class Kept(unittest.TestCase):
    def test_K11_no_pair_twice_and_the_earlier_first(self):
        rows = links("1")
        self.assertEqual(len({(frozenset((r["verse_a"], r["verse_b"])), r["plane"], r["language"]) for r in rows}), len(rows))
        place = dict(DB.execute("SELECT id, place FROM verse").fetchall())
        self.assertTrue(all(place[r["verse_a"]] < place[r["verse_b"]] for r in rows))
        self.assertGreaterEqual(min(r["bits"] for r in rows if r["plane"] == "verse"), 24)
        self.assertTrue(all(len(json.loads(r["shared"])) >= 2 for r in rows))
        stored = {(r["verse_a"], r["verse_b"]): (r["bits"], len(json.loads(r["shared"]))) for r in rows if (r["plane"], r["language"]) == ("verse", "H")}
        self.assertEqual(stored, {(HEBREW.refs[a], HEBREW.refs[b]): (round(total, 2), shared) for a, b, shared, total in score.pairs(HEBREW) if shared >= 2})
        keeper = keep.Keeper(DB, {"H": {}})
        keeper.add("Gen.4.7", "Gen.3.16", "verse", "H", 42.4, ["H8669"], "echo")
        self.assertEqual(next(iter(keeper.rows))[:2], ("Gen.3.16", "Gen.4.7"))
        with self.assertRaises(ValueError):
            keeper.add("Gen.3.16", "Gen.4.7", "verse", "H", 42.4, ["H8669"], "echo")

    def test_K12_the_public_list_is_marked(self):
        ask = keep.listed(DB)
        self.assertTrue(ask("2Kgs.19.1", "Isa.37.1") and ask("Isa.37.1", "2Kgs.19.1"))
        twins = links("verse_a LIKE '2Kgs.19.%' AND verse_b LIKE 'Isa.37.%' AND plane = 'verse'")
        self.assertGreater(sum(r["listed"] == 1 for r in twins) / len(twins), .6)
        # Genesis 1:1 points to Proverbs 8:22-30, and this copy of the list kept only 22 and 30
        self.assertEqual([ask("Gen.1.1", f"Prov.8.{n}") for n in (21, 22, 25, 30, 31)], [0, 1, 2, 1, 0])
        self.assertEqual(ask("Esth.4.14", "Lev.11.10"), 0)
        self.assertEqual({r["listed"] for r in links("1")}, {0, 1, 2})

    def test_K13_two_tellings_and_an_echo(self):
        self.assertEqual(sort.sort({1, 2, 3, 4}, {1, 2, 3}), "twice told")
        self.assertEqual(sort.sort({1, 2, 3, 4, 5}, {1, 2, 6, 7, 8}), "shared phrase")
        self.assertEqual(sort.sort({1, 2, 3, 4, 5, 6, 7}, {1, 8, 9, 10, 11, 12}), "echo")
        self.assertNotEqual(sort.sort({1, 2}, {1, 2}), "twice told")  # two words are all it has
        told = links("plane = 'verse' AND verse_a LIKE '%Sam.%' AND verse_b LIKE '1Chr.%'")
        self.assertGreater(sum(r["sort"] == "twice told" for r in told), len(told) / 2.1)

    def test_K28_every_link_has_one_plane(self):
        self.assertEqual({r[0] for r in DB.execute("SELECT DISTINCT plane FROM link")}, {"word", "verse", "passage"})
        parts = keep.passages(DB)
        self.assertEqual(sum(map(len, parts)), 23213)
        self.assertEqual((parts[0][0], parts[0][-1]), ("Gen.1.1", "Gen.1.5"))  # the first day, and not the first chapter
        self.assertTrue(all(len({v.split(".")[0] for v in part}) == 1 for part in parts))
        starts = {part[0] for part in parts}
        for r in links("plane = 'passage'"):
            self.assertTrue({r["verse_a"], r["verse_b"]} <= starts)
            self.assertGreaterEqual(len(json.loads(r["shared"])), 2)
        with self.assertRaises(ValueError):
            keep.Keeper(DB, {"H": {}}).add("Gen.1.1", "Gen.1.2", "chapter", "H", 30, [], "echo")


class MoreProof(unittest.TestCase):
    def test_K14_holy_holy_holy(self):
        row, = links("verse_a = 'Isa.6.3' AND verse_b = 'Rev.4.8' AND plane = 'word'")
        self.assertIn("G40,G40,G40", ",".join(json.loads(row["shared"])))
        stock = DB.execute("SELECT count(*) FROM link WHERE plane = 'word' AND shared = '[\"H3541\",\"H559\",\"H3068\"]'").fetchone()[0]
        self.assertEqual(stock, 0)  # thus says the LORD
        for name in ("word H", "word G", "word across"):
            row = NUMBERS["lines"][name]["0"]
            self.assertGreater(row["real"], 8 * row["shuffled"], name)

    def test_K15_roots_stay_off_unless_they_beat_luck(self):
        self.assertFalse(NUMBERS["roots"]["on"])
        self.assertEqual(NUMBERS["roots"]["on"], NUMBERS["roots"]["shuffled"] <= .1 * NUMBERS["roots"]["real"])
        self.assertTrue(phrase.root_scorer(100, 9)["on"])
        self.assertFalse(phrase.root_scorer(100, 11)["on"])

    def test_K16_near_words_are_reported_apart(self):
        main = sense.partners(DB)
        self.assertGreater(NUMBERS["near_words"]["real"], 10 * NUMBERS["near_words"]["shuffled"])
        a, b = "Gen.1.4", "Isa.5.20"
        near = sense.between(HEBREW, main, a, b)
        self.assertEqual(set(near), {"bits", "words"})
        self.assertTrue(all(x != y and main[x] == main[y] == g for x, y, g in near["words"]))
        small = sets.Verses(["A.1.1", "B.1.1", "C.1.1"], [{1}, {2}, {3}])
        self.assertEqual(sense.between(small, {1: 50, 2: 50}, "A.1.1", "B.1.1"), {"bits": round(math.log2(3) / 2, 1), "words": [[1, 2, 50]]})
        self.assertFalse(links("plane NOT IN ('word', 'verse', 'passage')"))


class Roads(unittest.TestCase):
    def test_K17_near_verses_without_loading_the_table(self):
        import time
        fresh = bridge.Finder(DB)
        fresh.near("Gen.1.1")
        start = time.time()
        found = fresh.near("Gen.3.16")
        self.assertLess(time.time() - start, .05)
        self.assertEqual(set(found["Gen.4.7"]), {"H8669", "H4910"})
        self.assertTrue(any(v.startswith("Rev.") for v in found))

    def test_K18_two_verses_meet(self):
        self.assertEqual(round(FINDER.bridge("Gen.3.16", "Gen.4.7")["direct"]["bits"]), 42)
        found = FINDER.bridge("Rom.3.28", "Jas.2.24")
        self.assertEqual((found["state"], found["direct"]["words"]), ("direct", ["G1344", "G2041", "G4102"]))
        self.assertEqual(found["middle"]["verse"], "Gal.2.16")
        found = FINDER.bridge("Exod.20.5", "Ezek.18.20")
        self.assertEqual((found["state"], found["middle"]["verse"]), ("by way of", "Isa.13.11"))
        self.assertEqual(found["middle"]["bits"], min(found["middle"]["first"]["bits"], found["middle"]["second"]["bits"]))
        self.assertEqual(FINDER.bridge("Isa.6.3", "Rev.4.8")["state"], "direct")

    def test_K19_a_no_is_an_answer(self):
        found = FINDER.bridge("Esth.4.14", "Lev.11.10")
        self.assertEqual((found["state"], found["direct"], found["middle"]), (bridge.NONE, None, None))
        said = bridge.no(found, NUMBERS["bridge"])
        self.assertIn("No bridge", said)
        self.assertIn(f"{NUMBERS['bridge']['bridged_by_luck']} of 600 random pairs", said)
        found = FINDER.bridge("Isa.45.7", "1John.1.5")
        self.assertEqual((found["state"], found["shared"]), (bridge.NONE, ["G5457"]))

    def test_K20_luck_seldom_builds_a_bridge(self):
        rate = NUMBERS["bridge"]
        self.assertEqual(rate["random_pairs"], 600)
        self.assertLess(rate["bridged_by_luck"], 600 / 40)
        self.assertLessEqual(abs(rate["bridged_by_luck"] - MEASURED_LINKS["bridge"]["bridged_by_luck"]), 3)


class Axes(unittest.TestCase):
    def test_K21_one_shape_for_every_axis(self):
        self.assertEqual(len(index.SHAPE["bits"]), 4)
        code = (ROOT / "src" / "link" / "marker.py").read_text(encoding="utf-8") + (ROOT / "src" / "link" / "axes" / "index.py").read_text(encoding="utf-8") \
            + (ROOT / "src" / "link" / "tension.py").read_text(encoding="utf-8")
        for name in index.axes():
            self.assertNotIn(name, code)

    def test_G01_G02_G03_G04_G05_G06_G07_G08_G09_G10_G11_G12_each_axis_is_proved_by_verses(self):
        every = index.axes()
        self.assertEqual(len(every), 12)
        for name, axis in every.items():
            self.assertEqual(marker.bits(marker.marks(DB, axis["both"]))[axis["both"]][name], 3, f"{axis['both']} should hold both poles of {name}")
            self.assertTrue(axis["notes"])
            for pole, side in enumerate(axis["poles"]):
                for word in side["words"]:
                    one = {name: {**axis, "poles": [{"name": "x", "words": [word] if pole == k else [{"word": 0, "proof": ""}]} for k in (0, 1)]}}
                    self.assertTrue(marker.marks(DB, word["proof"], one), f"{name}: {word['word']} is not used so in {word['proof']}")

    def test_G13_a_new_file_works_at_once_and_an_empty_pole_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for path in index.FOLDER.glob("*.json"):
                shutil.copy(path, folder)
            axis = {"axis": "high_low", "poles": [{"name": "high", "words": [{"word": 7311, "proof": "Ps.99.2"}]}, {"name": "low", "words": [{"word": 8213, "proof": "Ps.75.8"}]}], "both": "Ps.75.8", "notes": ["A test."]}
            (folder / "high_low.json").write_text(json.dumps(axis))
            every = index.axes(folder)
            self.assertEqual(len(every), 13)
            self.assertEqual(marker.bits(marker.marks(DB, "Ps.75.8", every))["Ps.75.8"]["high_low"], 3)
            for broken in ({**axis, "poles": [axis["poles"][0], {"name": "low", "words": []}]}, {**axis, "poles": [axis["poles"][0]] * 2}, {k: v for k, v in axis.items() if k != "notes"}):
                (folder / "high_low.json").write_text(json.dumps(broken))
                with self.assertRaises(index.BadAxis):
                    index.axes(folder)

    def test_K22_two_bits_and_the_word_that_set_them(self):
        found = marker.marks(DB, "Gen.1.4")
        self.assertEqual(marker.bits(found)["Gen.1.4"]["light_dark"], 3)
        gloss = {r[0]: r[1] for r in DB.execute("SELECT position, gloss FROM word WHERE verse = 'Gen.1.4'")}
        self.assertEqual([gloss[m.position] for m in found if m.axis == "light_dark"], ["the light", "the light", "the darkness"])
        turned = [m for m in marker.marks(DB, "1Sam.1.11") if m.axis == "remember_forget"]
        self.assertEqual([(m.named, m.pole) for m in turned], [(0, 0), (1, 0)])  # remember me, and do not forget: both words named, one thing said
        self.assertEqual(DB.execute("SELECT count(*) FROM held").fetchone()[0], len(set(marker.marks(DB))))

    def test_K23_an_axis_that_disagrees_with_the_hand_is_off(self):
        by_hand = index.hand()
        self.assertEqual(len(by_hand["verses"]), 60)
        self.assertEqual(NUMBERS["axes"], json.loads(json.dumps(marker.calibrate(DB))))
        for name, row in NUMBERS["axes"].items():
            self.assertEqual(row["on"], row["percent"] >= 90, name)
            self.assertEqual(len(row["differ"]), row["touched"] - row["same"])
        wrong = {"verses": {verse: {"light_dark": "B"} for verse in ("Gen.1.3", "Gen.1.4")}}
        self.assertFalse(marker.calibrate(DB, by_hand=wrong)["light_dark"]["on"])

    def test_K24_a_seeming_contradiction_ranks_high(self):
        found = tension.tensions(DB, {name for name, row in NUMBERS["axes"].items() if row["on"]})
        at = [{x[3], x[4]} for x in found].index({"Prov.26.4", "Prov.26.5"})
        self.assertLess(at, len(found) / 20)
        self.assertEqual(tension.compare({"x": 1, "y": 3, "z": 1}, {"x": 2, "y": 1, "w": 2}), (["x"], ["x", "y"]))


class Mirrors(unittest.TestCase):
    def test_K25_blood_and_mankind_turn_around(self):
        runs = dict(mirror.runs_of(DB))
        self.assertEqual(mirror.returns(runs["Gen.9.6"]), [8210, 1818, 120])
        self.assertEqual(mirror.returns([1, 2, 3, 3, 2, 1]), [1, 2, 3])
        self.assertEqual(len(mirror.returns([1, 2, 3, 3, 2, 1, 4, 3, 1])), 3)  # words used three times pair in several ways
        self.assertEqual(mirror.returns([1, 2, 3, 1, 2, 3], False), [1, 2, 3])
        self.assertEqual(len(mirror.returns([1, 2, 3, 1, 2, 3])), 1)

    def test_K26_mirrors_against_shuffled_verses(self):
        for name in ("deep_mirrors", "same_order"):
            self.assertEqual(NUMBERS[name], MEASURED_LINKS[name])
        self.assertLess(NUMBERS["deep_mirrors"]["real"], NUMBERS["deep_mirrors"]["shuffled"])

    def test_K27_a_folded_chapter_would_be_seen(self):
        refs = [f"Gen.1.{i + 1}" for i in range(12)]
        folded = sets.Verses(refs, [frozenset({2 * min(i, 11 - i), 2 * min(i, 11 - i) + 1, 100 + i}) for i in range(12)])
        found = mirror.chapters(folded)["found"]
        self.assertEqual([f[0] for f in found], ["Gen.1"])
        self.assertGreater(found[0][1], found[0][2][2])
        row = NUMBERS["chapters"]
        self.assertEqual((row["tested"], len(row["found"])), (MEASURED_LINKS["chapters"]["tested"], MEASURED_LINKS["chapters"]["found"]))
        self.assertGreater(row["tested"], 850)
        self.assertTrue(all(len(f[2]) == 3 for f in row["found"]))


class Maps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.place = {r[0]: i for i, r in enumerate(DB.execute("SELECT id FROM verse ORDER BY place"))}
        cls.index = json.loads((LINKS / "original.json").read_text(encoding="utf-8"))

    def test_K29_every_link_is_in_one_deepest_tile(self):
        self.assertEqual(tiles.possible(len(self.place)), MEASURED["size"]["tile_levels"])
        self.assertEqual(sum(tiles.possible(len(self.place))), MEASURED["size"]["tiles"])
        body = (LINKS / "original.bin").read_bytes()
        dots = {}
        for tx, ty, start, count in self.index["levels"][0]:
            self.assertGreater(count, 0)
            for i in range(start, start + count):
                x, y, *rest = body[6 * i:6 * i + 6]
                self.assertNotIn((tx * 256 + x, ty * 256 + y), dots)
                dots[tx * 256 + x, ty * 256 + y] = rest
        rows = links("1")
        self.assertEqual({(self.place[r["verse_a"]], self.place[r["verse_b"]]) for r in rows}, set(dots))
        for r in rows:
            self.assertGreaterEqual(dots[self.place[r["verse_a"]], self.place[r["verse_b"]]][0], min(255, round(r["bits"])))
        edge = tiles.pyramid([tiles.Dot(255, 256, 40.0, 0, 1, 0), tiles.Dot(256, 511, 30.0, 0, 1, 0)], 600)[0]
        self.assertEqual(list(edge), [(0, 1), (1, 1)])

    def test_K30_the_strongest_link_shows_at_every_level(self):
        dots = [tiles.Dot(10, 500, 90.0, 0, 1, 0), tiles.Dot(11, 501, 30.0, 1, 0, 1), tiles.Dot(300, 301, 20.0, 0, 1, 0)]
        for k, level in enumerate(tiles.pyramid(dots, 600)):
            here = [d for held in level.values() for d in held if (d.x, d.y) == (10 >> k, 500 >> k)]
            self.assertEqual([d.bits for d in here], [90.0])
        top = max(links("1"), key=lambda r: r["bits"])
        for k, level in enumerate(self.index["levels"]):
            x, y = self.place[top["verse_a"]] >> k, self.place[top["verse_b"]] >> k
            self.assertIn((x, y, 255), {(d.x, d.y, d.bits) for d in tiles.read(LINKS, "original", k, x // 256, y // 256)})

    def test_K31_four_maps_one_size(self):
        for name in tiles.LANGUAGES:
            index_of = json.loads((LINKS / f"{name}.json").read_text(encoding="utf-8"))
            self.assertEqual((index_of["verses"], len(index_of["levels"])), (31152, 8), name)
            self.assertEqual((LINKS / f"{name}.bin").stat().st_size, 6 * sum(row[3] for level in index_of["levels"] for row in level), name)
        for name in ("greek", "latin", "english"):
            row = NUMBERS["maps"][name]["lines"]["50"]
            self.assertGreater(row["real"], 20 * row["shuffled"], name)
        latin = dict(DB.execute("SELECT verse, text FROM version WHERE plane = 'latin'").fetchall())
        for verse, opens in (("Ps.23.1", "Psalmus David. Dominus regit me"), ("Ps.116.10", "Alleluja. Credidi"), ("Ps.147.12", "Alleluja. Lauda, Jerusalem"), ("Ps.10.1", "Ut quid, Domine")):
            self.assertTrue(latin[versions.latin_id(verse, verse)].startswith(opens), verse)


class OneCommand(unittest.TestCase):
    def test_K32_the_numbers_file_says_what_the_book_says(self):
        self.assertEqual(NUMBERS["hebrew"]["real"], MEASURED["links"]["no_names"]["real"])
        self.assertEqual({b: row[0] for b, row in NUMBERS["sources"].items()}, {b: row["links"] for b, row in MEASURED_LINKS["sources"].items()})
        self.assertEqual(sum(NUMBERS["stored"].values()), DB.execute("SELECT count(*) FROM link").fetchone()[0])

    def test_K32_a_stop_half_way_leaves_what_was_there(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "links").mkdir()
            (folder / "links" / "numbers.json").write_text('{"old": 1}')
            path = folder / "book.db"
            with contextlib.closing(sqlite3.connect(path)) as copy:
                DB.backup(copy)
            def fails(work):
                work.keeper.add("Gen.1.1", "Gen.1.2", "verse", "H", 30, ["H1", "H2"], "echo")
                work.keeper.write()
                raise OSError("No space left on device")
            with mock.patch.object(command, "home", lambda: folder), mock.patch.object(chance, "home", lambda: folder), mock.patch.object(command, "STEPS", (("breaks", fails),)):
                with self.assertRaises(OSError):
                    command.build(path, say=lambda line: None)
                self.assertEqual(chance.numbers(), {"old": 1})
            with contextlib.closing(connect(path, readonly=True)) as after:
                self.assertEqual(after.execute("SELECT count(*) FROM link").fetchone()[0], sum(NUMBERS["stored"].values()))


if __name__ == "__main__":
    unittest.main()
