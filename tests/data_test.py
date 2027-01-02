"""Atoms S-001 to S-026: the sources and the database."""

import concurrent.futures
import hashlib
import http.server
import re
import tempfile
import threading
import unittest
from pathlib import Path

from src.data import accents, books, clean, fetch, grammar, load_crosslist, load_english, load_gloss, load_greek, load_hebrew
from src.data import load_latin, load_lexicon, names, report, store, uses, versemap
from src.data.__main__ import NoRoom, build


class Pins(unittest.TestCase):
    def test_S001_every_file_has_a_commit_a_hash_and_a_licence(self):
        for row in fetch.PINS:
            self.assertRegex(row["commit"], r"^[0-9a-f]{40}$", row["path"])
            self.assertRegex(row["sha256"], r"^[0-9a-f]{64}$", row["path"])
            self.assertTrue(row["bytes"] > 0 and row["licence"], row["path"])
        self.assertEqual(len({fetch.place(row) for row in fetch.PINS}), len(fetch.PINS))


class Cut(http.server.BaseHTTPRequestHandler):
    """A server that promises a whole file and sends part of it."""
    body, send = b"", b""

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(self.send)

    def log_message(self, *args):
        pass


class Download(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.body = b"In the beginning" * 50
        self.row = {"repository": "a/b", "commit": "0" * 40, "path": "x/file.txt", "bytes": len(self.body),
                    "sha256": hashlib.sha256(self.body).hexdigest()}
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Cut)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}/"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.folder.cleanup()

    def get(self, sent):
        Cut.send = sent
        return fetch.download(self.row, self.folder.name, self.url)

    def test_S002_a_file_cut_short_never_gets_its_name(self):
        with self.assertRaises(fetch.ShortFile):
            self.get(self.body[:-7])
        self.assertEqual([p for p in Path(self.folder.name).rglob("*") if p.is_file()], [])
        self.assertEqual(self.get(self.body).read_bytes(), self.body)
        self.assertEqual(fetch.fetch_one(self.row, self.folder.name), "here")

    def test_S003_one_changed_byte_stops_and_names_the_file(self):
        with self.assertRaisesRegex(fetch.HashMismatch, "file.txt"):
            self.get(b"X" + self.body[1:])
        self.assertFalse(fetch.place(self.row, self.folder.name).exists())

    def test_S003_a_pointer_is_not_the_file(self):
        path = Path(self.folder.name) / "big.tsv"
        path.write_bytes(b"version https://git-lfs.github.com/spec/v1\noid sha256:0\n")
        with self.assertRaisesRegex(fetch.HashMismatch, "pointer"):
            fetch.check(path, "0" * 64)


class Database(unittest.TestCase):
    def test_S004_opening_twice_changes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            look = "SELECT type, name, sql FROM sqlite_master ORDER BY name"
            first = [tuple(r) for r in store.connect(Path(tmp) / "b.db").execute(look)]
            self.assertEqual(first, [tuple(r) for r in store.connect(Path(tmp) / "b.db").execute(look)])
            tables = {name for kind, name, _ in first if kind == "table"}
            self.assertLessEqual({"verse", "word", "lemma", "use", "link", "contrast", "claim"}, tables)
            own = {r["name"] for r in store.mine(Path(tmp) / "m.db").execute("SELECT name FROM sqlite_master")}
            self.assertLessEqual({"met", "event", "entry", "change"}, own)

    def test_S005_a_second_writer_is_refused_in_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            one, two = (store.connect(Path(tmp) / "b.db") for _ in range(2))
            with store.writing(one):
                with self.assertRaisesRegex(store.Busy, "already writing"):
                    with store.writing(two):
                        pass
            with store.writing(two):
                two.execute("INSERT INTO lesson VALUES (1, '', '', '')")

    def test_S005_six_first_openings_at_once(self):
        for _ in range(15):
            with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor(6) as pool:
                together = threading.Barrier(6)

                def first():
                    together.wait()
                    store.mine(Path(tmp) / "m.db").close()
                for done in [pool.submit(first) for _ in range(6)]:
                    done.result()

    def test_S025_a_full_phone_is_refused_before_anything_is_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(NoRoom, "Free some space"):
                build(Path(tmp) / "b.db", need=10 ** 18)
            self.assertEqual(list(Path(tmp).iterdir()), [])


class Books(unittest.TestCase):
    def test_S006_every_style_maps_to_all_66_and_back(self):
        every = books.all_books()
        self.assertEqual((len(every), len(books.all_books("hebrew"))), (66, 39))
        for book in every:
            self.assertIs(books.by_osis(book.osis), book)
            self.assertIs(books.by_macula(book.macula), book)
            self.assertIs(books.by_english(book.english), book)
        self.assertEqual({books.by_english(n).osis for n in ("Song of Songs", "Canticles", "Song of Solomon")}, {"Song"})
        self.assertEqual(books.title("1Sam.3.4"), "1 Samuel 3:4")


class Hebrew(unittest.TestCase):
    def test_S007_verses_and_words(self):
        self.assertEqual((len(load_hebrew.verses()), load_hebrew.word_count()), (23213, 305507))

    def test_S008_every_piece_has_a_tag_and_mismatches_are_listed(self):
        bad = load_hebrew.mismatches()
        self.assertEqual(len(bad), len(set(bad)))
        text = dict(load_hebrew.verses())
        for words in text.values():
            for word in words:
                self.assertTrue(all(piece.tag for piece in load_hebrew.split_word(word)))
        first = [(p.text, p.number, p.tag) for p in load_hebrew.split_word(text["Gen.1.1"][0])]
        self.assertEqual([(clean.letters(t), n, g) for t, n, g in first], [("ב", None, "R"), ("ראשית", 7225, "Ncfsa")])

    def test_S009_margin_readings(self):
        found = load_hebrew.margins()
        self.assertEqual((len(found), sum(not read for *_, read in found)), (1260, 6))
        text = dict(load_hebrew.verses())
        here = next(row for row in found if row[0] == "Gen.8.17")
        self.assertEqual(clean.letters(here[2]), "הוצא")
        self.assertEqual(clean.letters(text["Gen.8.17"][here[1] - 1].text), "הוצא")
        self.assertEqual(clean.letters(here[3]), "היצא")

    def test_S010_every_code_decodes(self):
        seen = {(piece.tag, piece.language) for _, words in load_hebrew.verses() for word in words for piece in load_hebrew.split_word(word)}
        self.assertEqual([code for code in sorted(seen) if grammar.decode(*code)["unknown"]], [])

    def test_S010_the_names_are_the_right_names(self):
        text = dict(load_hebrew.verses())
        hand = [("Gen.1.1", 2, "verb, qal perfect, third person, masculine, one"),        # he created
                ("Gen.1.3", 3, "verb, qal jussive, third person, masculine, one"),        # let there be
                ("Gen.1.28", 7, "verb, qal imperative, second person, masculine, many"),   # be fruitful
                ("Gen.2.16", 9, "verb, qal infinitive absolute"),                          # eating
                ("Gen.2.4", 7, "verb, qal infinitive construct"),                          # to make, in 'in the day of making'
                ("Gen.3.14", 8, "verb, qal passive participle, masculine, one, standing alone")]  # cursed
        for ref, position, want in hand:
            found = [grammar.phrase(p.tag, p.language) for w in text[ref] for p in load_hebrew.split_word(w) if p.tag[:1] == "V"]
            self.assertIn(want, found, (ref, position))


class Sources(unittest.TestCase):
    def test_S011_dictionary(self):
        self.assertEqual((len(load_lexicon.entries()), load_lexicon.broken_roots()), (8674, []))
        self.assertIn("rib", load_lexicon.king_james(load_lexicon.entries()[6763]["renderings"]))
        self.assertEqual(load_lexicon.king_james("× again, (even (so)) call  out, x."), ["again", "call out", "x"])

    def test_S012_S013_glosses_sit_beside_their_words(self):
        text, pieces, matched, missed = dict(load_hebrew.verses()), 0, 0, []
        for ref, group in load_gloss.by_verse():
            places = load_gloss.joined(text[ref], group)
            pieces += len(places)
            matched += sum(at is not None for _, at in places)
            if any(at is None for _, at in places):
                missed.append(ref)
            if ref == "Gen.1.1":
                self.assertEqual([(row.gloss, at) for row, at in places][:4], [("in", 1), ("beginning", 1), ("he created", 2), ("God", 3)])
        self.assertEqual(pieces, 475911)
        self.assertGreater(matched / pieces, .99)
        self.assertIn("Gen.8.17", missed)

    def test_S013_a_word_cut_another_way_does_not_shift_the_rest(self):
        self.assertEqual(load_gloss.align([(1, "אבגד"), (2, "הוזח"), (3, "טיכל")], ["אב", "גד", "XX", "הוזח", "טיכל"]), [1, 1, None, 2, 3])

    def test_S014_greek(self):
        self.assertEqual(len(load_greek.verses()), 7939)
        want = {"John.7.53"} | {f"John.8.{n}" for n in range(1, 12)}
        self.assertLessEqual(want, load_greek.doubtful().keys())
        self.assertLess(load_greek.doubtful()["Mark.16.8"], len(dict(load_greek.verses())["Mark.16.8"]))
        self.assertNotIn("John.8.12", load_greek.doubtful())

    def test_S015_added_words_are_marked(self):
        line = load_english.verses()["2Sam.21.19"]
        self.assertEqual(load_english.added(line)[0], "the brother of")
        self.assertNotIn("[", load_english.plain(line))

    def test_S016_latin_psalms(self):
        self.assertIn("Dominus regit me", load_latin.verses()["Ps.22.1"])
        self.assertEqual([load_latin.english_psalm(n) for n in (1, 9, 10, 22, 112, 113, 114, 115, 116, 145, 146, 147, 148, 150)],
                         [1, 9, 11, 23, 113, 114, 116, 116, 117, 146, 147, 147, 148, 150])

    def test_S017_every_hebrew_verse_finds_an_english_one(self):
        self.assertEqual([ref for ref, _ in load_hebrew.verses() if versemap.english_of(ref) not in load_english.verses()], [])
        self.assertEqual(versemap.english_of("Joel.3.1"), "Joel.2.28")

    def test_S018_public_list(self):
        self.assertEqual((len(load_crosslist.links()), len(load_crosslist.pairs())), (432949, 381069))


class Counts(unittest.TestCase):
    def test_S019_names(self):
        self.assertEqual(len(names.names()), 2395)
        self.assertIn(3068, names.names())

    def test_S020_uses(self):
        self.assertEqual((len(uses.uses()[6763]), len(uses.uses()[8669])), (41, 3))

    def test_S021_five_hundred_words(self):
        self.assertEqual(uses.coverage()["table"][500]["words"], 77.0)
        self.assertEqual(len(uses.ranked()), len(set(uses.ranked())))

    def test_S024_one_word_from_two_files(self):
        shin, dot, qamats, chant = "\u05e9", "\u05c1", "\u05b8", "\u0591"
        self.assertTrue(clean.same(shin + dot + qamats, shin + qamats + dot + chant))
        self.assertFalse(clean.same(shin + dot + qamats, shin + dot))


class Accents(unittest.TestCase):
    def test_S022_the_main_rest(self):
        self.assertEqual(len(accents.MARKS), 31)
        self.assertEqual(accents.count_marks()["percent"], 92.1)

    def test_S023_genesis_1_1(self):
        words = dict(load_hebrew.verses())["Gen.1.1"]
        # in the beginning | God created || the heavens | and the earth, each cut once more
        self.assertEqual(accents.tree("Gen.1.1", words), ((1, (2, 3, None), "\u0596"), ((4, 5, None), (6, 7, None), "\u0596"), "\u0591"))

    def test_S023_every_word_is_in_every_tree_once(self):
        for ref, words in load_hebrew.verses():
            self.assertEqual(accents.leaves(accents.tree(ref, words)), list(range(1, len(words) + 1)), ref)


class Report(unittest.TestCase):
    def test_S026_every_licence_named(self):
        page = report.page({"Hebrew verses": 23213})
        for row in fetch.PINS:
            for part in (row["repository"], row["commit"], row["sha256"]):
                self.assertIn(part, page)
            self.assertIn(re.sub("'", "&#x27;", row["licence"]), page)
