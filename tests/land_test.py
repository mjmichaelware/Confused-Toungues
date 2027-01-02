"""Gate 7: what the land, the river, the bridge and the visions are drawn from, and the pages that stand in for them where nothing can be drawn."""

import collections
import json
import re
import struct
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from src.data.fetch import home
from src.data.store import connect
from src.lex import river
from src.link import chance, pair, tiles, visions
from src.serve import export, how, readable, routes, seek

DB = connect(readonly=True)
LINKS = home() / "links"
MAPS = pair.maps(DB, LINKS)


def dots(name, level):
    """Every dot of a level, out of the pieces a page would ask for: {(x, y): (bits, language, plane, listed)}"""
    out = {}
    for k, sx, sy in MAPS["maps"][name]["sheets"]:
        if k == level:
            for x, y, *rest in struct.iter_unpack("<HHBBBB", routes.record(DB, f"map/{name}/{k}/{sx}.{sy}")):
                assert (sx * 2048 + x, sy * 2048 + y) not in out, "a dot is drawn twice"
                out[sx * 2048 + x, sy * 2048 + y] = rest
    return out


class Map(unittest.TestCase):
    def test_V_09_every_dot_comes_once_and_nothing_empty_is_listed(self):
        for name in tiles.LANGUAGES:
            found = dots(name, 0)
            self.assertEqual(len(found), MAPS["maps"][name]["real"][0], name)
            self.assertTrue(all(tiles.sheet(LINKS, name, *at) for at in MAPS["maps"][name]["sheets"]))
            self.assertFalse(tiles.sheet(LINKS, name, 0, 15, 0))  # the last verse before the first: the empty half

    def test_V_11_no_pair_is_drawn_twice(self):
        for name in tiles.LANGUAGES:
            self.assertTrue(all(x < y for x, y in dots(name, 0)), name)

    def test_V_10_a_dot_of_a_far_view_is_the_strongest_of_what_it_stands_for(self):
        near, far = dots("original", 0), dots("original", 7)
        best = collections.defaultdict(int)
        for (x, y), (bits, *_) in near.items():
            best[x >> 7, y >> 7] = max(best[x >> 7, y >> 7], bits)
        self.assertEqual({at: bits for at, (bits, *_) in far.items()}, dict(best))

    def test_V_13_every_dot_has_its_proof_and_its_odds(self):
        refs = [r[0] for r in DB.execute("SELECT id FROM verse ORDER BY place")]
        for name in tiles.LANGUAGES:
            asked = collections.defaultdict(set)
            for x, y in dots(name, 0):
                book, verse = refs[x].rsplit(".", 1)
                asked[book].add(f"{verse}-{refs[y]}")
            for book in list(asked)[::40]:
                body = routes.record(DB, f"pairs/{book}")
                for key in asked[book]:
                    plane, language, bits, listed, sort, proof, odds = body["maps"][name][key][0]
                    self.assertTrue(proof, key)
                    self.assertIn("luck", body["odds"][odds].lower())

    def test_V_14_the_shares_that_are_told_are_the_counts_that_were_made(self):
        for name, held in MAPS["maps"].items():
            strong = collections.Counter(bits for bits, *_ in dots(name, 0).values())
            for bits in (0, 30, 60, 120):
                self.assertAlmostEqual(held["real"][bits], sum(n for b, n in strong.items() if b >= bits), delta=held["real"][bits] * .02 + 3)  # a dot keeps whole bits only
            self.assertTrue(all(a >= b for a, b in zip(held["real"], held["real"][1:])))

    def test_V_15_a_lost_link_is_strong_in_hebrew_and_nowhere_on_the_other_map(self):
        first = dots("original", 0)
        self.assertEqual(MAPS["maps"]["original"]["sunk"], [])
        for name in tiles.LANGUAGES[1:]:
            there, sunk = dots(name, 0), MAPS["maps"][name]["sunk"]
            self.assertEqual(len(sunk), 300)
            self.assertTrue(all((x, y) in first and (x, y) not in there and first[x, y][0] == bits for x, y, bits in sunk), name)
        place = {r["id"]: r["place"] for r in DB.execute("SELECT id, place FROM verse")}
        least = min(place.values())
        english = {(x, y) for x, y, _ in MAPS["maps"]["english"]["sunk"]}
        self.assertIn((place["Ps.35.4"] - least, place["Ps.40.15"] - least), english)

    def test_V_12_every_place_can_be_named(self):
        """The same sum the page does: books, chapters and the numbers a Greek edition leaves out."""
        out = []
        for code, _, _, chapters in routes.record(DB, "books"):
            for c, n in enumerate(chapters, 1):
                gaps, verse = MAPS["gaps"].get(f"{code}.{c}", []), 0
                for _ in range(n):
                    verse += 1
                    while verse in gaps:
                        verse += 1
                    out.append(f"{code}.{c}.{verse}")
        self.assertEqual(out, [r[0] for r in DB.execute("SELECT id FROM verse ORDER BY place")])


class Rivers(unittest.TestCase):
    def test_V_21_no_use_is_lost_on_the_way(self):
        for codes in (["H2617"], ["H6763"], ["H5315"], ["H2398", "H5771", "H6588"], ["G40"], ["G4102"]):
            body = river.river(DB, codes)
            for k, flows in enumerate(body["flows"]):
                for side in (0, 1):
                    into = collections.Counter()
                    for f in flows:
                        into[f[side]] += f[2]
                    if codes[0][0] == "H" or len(body["columns"][k + side]) > 1:
                        self.assertEqual([into[i] for i in range(len(body["columns"][k + side]))], [row["n"] for row in body["columns"][k + side]], codes)
            total = body["columns"][1 if codes[0][0] == "H" else 2]
            self.assertTrue(all(row["n"] >= .03 * sum(r["n"] for r in total) for row in total if row["key"] not in ("others", "none")))

    def test_V_21_the_river_agrees_with_the_word_page(self):
        uses = DB.execute("SELECT count(*) FROM piece WHERE lemma = 2617").fetchone()[0]
        body, page = river.river(DB, ["H2617"]), routes.record(DB, "word/H2617")
        self.assertEqual(body["uses"], uses)
        first = body["columns"][1][0]
        self.assertEqual((first["sound"], first["n"]), (page["greek"]["partners"][0]["sound"], page["greek"]["partners"][0]["times"]))
        self.assertIsNone(river.river(DB, ["H9999"]))

    def test_V_21_every_eighth_word_has_a_river_or_a_plain_none(self):
        """Some partners in the sources stand in no dictionary; a river must not break on them."""
        for language, number in DB.execute("SELECT language, number FROM lemma WHERE count > 0 AND number % 24 = 3").fetchall():
            body = river.river(DB, [f"{language}{number}"])
            self.assertTrue(body is None or body["uses"] >= 0)


class Bridges(unittest.TestCase):
    KNOWN = {("Gen.3.16", "Gen.4.7"): "direct", ("Esth.4.14", "Lev.11.10"): "NO STRUCTURAL BRIDGE", ("Exod.20.5", "Ezek.18.20"): "by way of", ("Ps.35.4", "Ps.40.15"): "direct"}

    def test_V_22_every_proof_word_stands_where_it_is_said_to(self):
        for (a, b), state in self.KNOWN.items():
            body = pair.page(DB, a, b)
            self.assertEqual(body["state"], state)
            self.assertEqual(bool(body["steps"]), state != "NO STRUCTURAL BRIDGE")
            for step in body["steps"]:
                for w in step["words"]:
                    for verse, places in ((step["a"], w["at"]), (step["b"], w["there"])):
                        held = {r[0] for r in DB.execute("SELECT position FROM use WHERE verse = ? AND language = 'H' AND lemma = ?", (verse, int(w["word"][1:])))}
                        self.assertTrue(places and set(places) <= held, (verse, w))

    def test_V_22_many_askers_at_once_get_the_right_answers(self):
        def ask(i):
            ends = list(self.KNOWN)[i % len(self.KNOWN)]
            mine = connect(readonly=True)
            try:
                return pair.page(mine, *ends)["state"] == self.KNOWN[ends]
            finally:
                mine.close()
        with ThreadPoolExecutor(8) as crowd:
            self.assertTrue(all(crowd.map(ask, range(64))))

    def test_V_24_the_two_chapters_and_only_shared_words(self):
        rows = visions.pages(DB)
        self.assertEqual(len({b for _, b, _, _ in rows}), len(rows))
        self.assertIn(["Ezek.1", "Rev.4"], [r[:2] for r in rows])
        body = visions.page(DB, "Ezek.1", "Rev.4")
        self.assertEqual([len(side) for side in body["sides"]], [28, 11])
        sounds = {w["sound"] for w in body["words"].values()}
        self.assertLessEqual({"aetos", "astrape", "krystallos", "thronos"}, sounds)
        for side in body["sides"]:
            self.assertEqual({w for v in side for w in v["held"]}, set(body["words"]))
            self.assertTrue(all(1 <= i <= len(v["words"]) for v in side for places in v["held"].values() for i in places))


class Site(unittest.TestCase):
    FILES = export.plan(DB)

    def test_V_05_every_word_page_and_book_is_in_the_plan(self):
        held = {name for names in self.FILES.values() for name in names}
        self.assertEqual(sum(map(len, self.FILES.values())), len(held), "a record is written twice")
        for language, number in DB.execute("SELECT language, number FROM lemma WHERE count > 0"):
            self.assertIn(f"word/{language}{number}", held)
            self.assertIn(f"card/{language}{number}", held)
        for (verse,) in DB.execute("SELECT id FROM verse"):
            self.assertIn(f"verse/{verse}", held)
        for code, _, _, chapters in routes.record(DB, "books"):
            self.assertLessEqual({f"chapter/{code}.{c}" for c in range(1, len(chapters) + 1)}, held)
        self.assertLess(len(self.FILES), 19_000)  # free hosts stop at twenty thousand files
        self.assertFalse([name for name in held if name.startswith(("mine", "log", "ask"))])

    def test_V_05_no_file_is_over_the_limit(self):
        """The heaviest of each kind, and the exporter itself stops at the first file that is over."""
        heavy = [export.packed(f"word/{r['language']}{r['number']}")[0] for r in DB.execute("SELECT language, number FROM lemma ORDER BY count DESC LIMIT 12")]
        heavy += [export.packed(f"uses/book.0.{r['language']}{r['number']}")[0] for r in DB.execute("SELECT language, number FROM lemma WHERE language = 'G' ORDER BY count DESC LIMIT 6")] + ["chapter/Ps.119", "chapter/Luke.1", "chapter/Num.7", "verse/Ps.119.3", "verse/Esth.8.0", "pairs/Num.7", "card/H1"]
        with tempfile.TemporaryDirectory() as folder:
            for name in heavy:
                count, size, missing = export.write(Path(folder), {name: self.FILES[name]})
                self.assertTrue(count == 1 and size <= export.LIMIT and not missing, name)
            with self.assertRaises(ValueError):
                export._write(Path(folder), "word/H0", {"x": "x" * export.LIMIT})

    def test_V_05_an_index_of_verses_holds_every_telling_word(self):
        shards, longs = seek.index(DB)
        self.assertEqual(len(longs), 31152)
        place = [r[0] for r in DB.execute("SELECT id FROM verse ORDER BY place")].index("Gen.4.7")
        flat, at, found = shards["do"]["door"], 0, set()
        for step in flat[::2]:
            at += step
            found.add(at)
        self.assertIn(place, found)

    def test_V_05_nothing_is_written_over(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "mine.txt").write_text("mine")
            self.assertIn("not empty", export.main([folder]))
            self.assertEqual([p.name for p in Path(folder).iterdir()], ["mine.txt"])


class Plain(unittest.TestCase):
    def test_V_01_a_page_keeps_its_look_to_itself(self):
        """A rule in the styles of the map and the bridge starts with a name no older page uses, so it cannot reach them."""
        older = "".join(p.read_text() for p in (routes.WEB / "css").glob("*.css") if p.name not in ("map.css", "bridge.css"))
        for name in ("map.css", "bridge.css"):
            text = re.sub(r"/\*.*?\*/", "", (routes.WEB / "css" / name).read_text(), flags=re.S)
            for first in re.findall(r"(?:^|[,}{])\s*\.([a-z][\w-]*)", text):
                self.assertNotRegex(older, rf"\.{first}\b(?![\w-])", f"{name}: .{first}")

    def test_V_25_every_source_chance_and_open_question_is_on_the_page(self):
        text = how.page().decode()
        self.assertNotRegex(text, r"<!-- (credits|pins|chance|order|ledger|corrections) -->")
        for name in ("CREDITS.md", "LEDGER.md", "CORRECTIONS.md"):
            rows = how.markdown(name)
            self.assertTrue(len(rows) > 8 and len({len(r) for r in rows}) == 1, name)
            for row in rows:
                plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", row[0]).replace("`", "").replace("'", "&#x27;")
                self.assertIn(readable.RUN.sub("", plain)[:40], re.sub(r"</?(?:code|a|bdi)[^>]*>", "", text))
        named = " ".join(row[0] for row in how.markdown("CREDITS.md"))
        for pin in json.loads((how.ROOT / "src/data/pins.json").read_text()):
            self.assertIn(pin["commit"][:12], text)
            self.assertTrue(pin["repository"].split("/")[1] in named or "bible_databases" in pin["repository"], pin["repository"])
        for line in chance.numbers()["lines"]["verse H"].values():
            self.assertGreater(line["real"], line["shuffled"])
        for name in ("index.html", "how.html"):
            self.assertIn('<a href="how.html">How we know</a>', (routes.WEB / name).read_text())

    def test_V_26_each_picture_has_a_page_of_words_with_scripts_off(self):
        for address, holds in {"map": ("all", "Matthew 3:12 and Luke 3:17"), "bridge": ("Gen.3.16-Gen.4.7", "teshuqah"), "visions": ("Ezek.1-Rev.4", "astrape"), "river": ("H2617", "eleos")}.items():
            name, body = readable.page(DB, {address: holds[0]}, routes.RECORDS | routes.LISTS)
            self.assertTrue(name)
            self.assertIn(holds[1], re.sub(r"</?(?:bdi|a)[^>]*>", "", body))

    def test_V_24_no_word_of_comment(self):
        _, body = readable.page(DB, {"visions": "Ezek.1-Rev.4"}, routes.RECORDS | routes.LISTS)
        self.assertNotRegex(body, r"(?i)\b(means|symbol|fulfil|prophec|because|shows that)\w* (that|of|the meaning)")

    def test_V_09_odd_addresses_are_refused(self):
        for path in ("map/original/9/0.0", "map/none/0/0.0", "map/original/0/0", "map/../0/0.0", "pairs/Gen", "pairs/Nope.1", "bridge/Gen.1.1", "bridge/Gen.1.1-Gen.99.1", "visions/Ezek.1-Rev.99", "river/H2617+G40", "river/x", "river/H1+H2+H3+H4+H5+H6+H7"):
            with self.assertRaises(routes.NotHere, msg=path):
                routes.record(DB, path)


if __name__ == "__main__":
    unittest.main()
