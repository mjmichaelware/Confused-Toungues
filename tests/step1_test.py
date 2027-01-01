"""Done-when checks for the atoms whose needs are already met. One failure stops the claim."""

import ast
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class StepOne(unittest.TestCase):
    def test_s001_every_pin_is_a_commit_and_a_hash(self):
        rows = load("src/data/pins.json")
        self.assertGreaterEqual(len(rows), 1)
        for row in rows:
            self.assertRegex(row["commit"], r"^[0-9a-f]{40}$", row["path"])
            self.assertRegex(row["sha256"], r"^[0-9a-f]{64}$", row["path"])
            self.assertIsInstance(row["bytes"], int)
            self.assertGreater(row["bytes"], 0)
            self.assertTrue(row["licence"])
            self.assertNotIn("refs/", row["commit"])
        hebrew = next(r for r in rows if r["path"].endswith("macula-hebrew.tsv"))
        greek = next(r for r in rows if r["path"].endswith("macula-greek-SBLGNT.tsv"))
        self.assertEqual(hebrew["sha256"], "965cb0599beed2fe31283b615bcc369178141c0e718a66d97518d94309cfc124")
        self.assertEqual(greek["sha256"], "7f71504fdee8659bdd9f85342e4103d645864c2851b8205915bb298f0c004cc5")
        self.assertGreater(hebrew["bytes"], 1000)

    def test_s002_a_short_file_never_lands(self):
        from src.data.fetch import ShortFile, commit_download

        with tempfile.TemporaryDirectory() as tmp:
            part = Path(tmp) / "file.part"
            dest = Path(tmp) / "file.xml"
            part.write_bytes(b"cut")
            with self.assertRaises(ShortFile):
                commit_download(part, dest, 99)
            self.assertFalse(dest.exists())
            self.assertFalse(part.exists())
            part.write_bytes(b"whole")
            commit_download(part, dest, 5)
            self.assertEqual(dest.read_bytes(), b"whole")

    def test_s003_one_changed_byte_names_the_file(self):
        from src.data.fetch import HashMismatch, gate

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Gen.xml"
            path.write_bytes(b"same")
            digest = __import__("hashlib").sha256(b"same").hexdigest()
            self.assertEqual(gate(path, digest), b"same")
            path.write_bytes(b"sane")
            with self.assertRaises(HashMismatch) as caught:
                gate(path, digest)
            self.assertIn("Gen.xml", str(caught.exception))
            pointer = Path(tmp) / "macula-hebrew.tsv"
            pointer.write_bytes(b"version https://git-lfs.github.com/spec/v1\noid sha256:abc\nsize 1\n")
            with self.assertRaises(HashMismatch) as caught:
                gate(pointer, digest)
            self.assertIn("macula-hebrew.tsv", str(caught.exception))

    def test_s004_opening_twice_changes_nothing(self):
        import sqlite3

        sql = (ROOT / "src/data/schema.sql").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            db = sqlite3.connect(Path(tmp) / "book.db")
            db.executescript(sql)
            first = db.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall()
            db.executescript(sql)
            second = db.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall()
            self.assertEqual(first, second)
            names = {row[1] for row in first}
            for table in ("verse", "word", "lemma", "use", "link", "contrast", "claim", "met", "event"):
                self.assertIn(table, names)
            columns = [row[1] for row in db.execute("PRAGMA table_info(met)")]
            self.assertNotIn("score", columns)
            self.assertNotIn("grade", columns)

    def test_s005_a_second_writer_is_refused(self):
        from src.data.store import Busy, connect, home_path, write_lock

        self.assertEqual(home_path().parent.name, "hebrew-book")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "book.db"
            first = connect(path)
            second = connect(path)
            write_lock(first)
            with self.assertRaises(Busy) as caught:
                write_lock(second)
            self.assertIn("second writer", str(caught.exception))

    def test_s006_each_style_maps_to_all_sixty_six(self):
        from src.data.books import all_books, by_english, by_macula, by_osis

        books = all_books()
        self.assertEqual(len(books), 66)
        self.assertEqual(len({b.osis for b in books}), 66)
        for book in books:
            self.assertIs(by_osis(book.osis), book)
            self.assertIs(by_macula(book.macula), book)
            self.assertIs(by_english(book.english), book)
        song = by_english("Song of Solomon")
        self.assertIs(by_english("Song of Songs"), song)
        self.assertIs(by_english("Canticles"), song)

    def test_s024_the_same_word_from_two_files_is_equal(self):
        from src.data.clean import letters, reading, same

        shin, dot, qamats, chant = "\u05e9", "\u05c1", "\u05b8", "\u0591"
        one = shin + dot + qamats
        two = shin + qamats + dot + chant
        self.assertTrue(same(one, two))
        self.assertEqual(reading(one), reading(two))
        self.assertEqual(letters(one), letters(two))
        self.assertNotEqual(one, two)

    def test_x03_twenty_seven_shapes_and_shin_is_one_letter(self):
        rows = load("src/lex/letters.json")
        self.assertEqual(len(rows), 27)
        shapes = [row["shape"] for row in rows]
        self.assertEqual(len(set(shapes)), 27)
        shin = next(row for row in rows if row["name"] == "shin")
        self.assertIn("same letter", shin["sin"])
        self.assertFalse(any(row["name"] == "sin" for row in rows))

    def test_x14_no_gloss_starts_with_than(self):
        for row in load("src/lex/glosses.json"):
            first = re.split(r"[\s,;/]", row["gloss"].strip())[0].lower()
            self.assertNotEqual(first, "than", row)

    def test_c001_the_example_loads(self):
        text = (ROOT / "src/claim/format.md").read_text(encoding="utf-8")
        example = text.split("```")[1]
        fields = {}
        for line in example.splitlines():
            if line[:2] in ("= ", "@ ", "w ", "k ", "x ", "s ", "n ", "o ", "a "):
                fields[line[0]] = line[2:]
        self.assertTrue(fields["="])
        self.assertTrue(fields["@"])
        self.assertIn("Gen.3.1", fields["@"])
        self.assertIn("H5175", fields["w"])

    def test_c012_unread_readings_stay_marked(self):
        rows = load("src/claim/readings.json")
        self.assertEqual(len(rows), 60)
        for row in rows:
            self.assertTrue(row["verse"])
            self.assertEqual(row["mark"], "not yet")

    def test_c013_the_book_is_not_flagged_and_a_plant_is(self):
        from src.claim.tone import flags, flags_in

        paths = list((ROOT / "book" / "parts").glob("*.txt"))
        paths += list((ROOT / "book" / "claims").glob("*.txt"))
        self.assertEqual(flags_in(paths), [])
        self.assertTrue(flags("God wants you to believe this."))

    def test_c014_every_note_is_marked(self):
        notes = load("src/claim/manuscripts.json")
        self.assertGreaterEqual(len(notes), 1)
        for note in notes:
            self.assertTrue(note.get("source") or note.get("mark"))

    def test_t01_fifty_five_lessons_each_with_a_contrast(self):
        from src.learn.lessons import load as lessons

        rows = lessons()
        self.assertEqual(len(rows), 55)
        self.assertEqual(rows[0]["id"], "LES-01")
        self.assertIn("CONTRAST", rows[0]["fields"])

    def test_k21_the_shape_has_no_axis_name(self):
        shape = load("src/link/axes/shape.json")
        self.assertIn("lemmas", shape["pole_a"])
        self.assertIn("lemmas", shape["pole_b"])
        self.assertIn("notes", shape)
        blob = json.dumps(shape).lower()
        for name in ("light", "holy", "clean", "life", "near", "open", "free", "remember", "speech", "seed", "bless"):
            self.assertNotIn(name, blob)

    def test_a03_two_writers_cannot_hold_the_lock(self):
        from src.agent.lock import Lock, LockBusy

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "writer.lock"
            first = Lock(path)
            first.acquire()
            with self.assertRaises(LockBusy):
                Lock(path).acquire()
            first.release()
            path.write_text("999999", encoding="utf-8")
            Lock(path).acquire()
            self.assertTrue(path.exists())

    def test_a04_twice_is_the_same(self):
        from src.agent.task import Task

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "done.txt"

            def is_done(_):
                return path.exists()

            def do(_):
                path.write_text("ok", encoding="utf-8")

            def check(_):
                return path.read_text(encoding="utf-8") == "ok"

            task = Task("mark", is_done, do, check)
            task.run(None)
            task.run(None)
            self.assertEqual(path.read_text(encoding="utf-8"), "ok")

    def test_p07_voice_answers_and_returns(self):
        from src.serve.device.voice import hebrew_voice

        self.assertIsInstance(hebrew_voice(timeout=0.4), bool)

    def test_p08_speech_stays_off(self):
        from src.serve.device.speech import hear

        self.assertIsNone(hear())

    def test_p09_the_picture_is_deleted(self):
        from src.serve.device.camera import take

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "page.jpg"
            path.write_bytes(b"not really a picture")
            self.assertEqual(take(path), b"not really a picture")
            self.assertFalse(path.exists())

    def test_p12_notice_is_off_and_never_at_night(self):
        from src.serve.device.notice import send

        self.assertFalse(send("tomorrow", 9, enabled=False))
        self.assertFalse(send("tomorrow", 23, enabled=True))
        self.assertTrue(send("tomorrow", 9, enabled=True))

    def test_p13_no_chores_under_thirty(self):
        from src.serve.device import power

        self.assertFalse(power.chores_allowed(29))
        self.assertTrue(power.chores_allowed(30))
        self.assertTrue(power.chores_allowed(10, charging=True))
        old = power._SUPPLY
        power._SUPPLY = Path("/no/such/power")
        try:
            self.assertFalse(power.chores_allowed())
        finally:
            power._SUPPLY = old

    def test_v01_paper_on_ground_clears_seven(self):
        def channel(pair):
            value = int(pair, 16) / 255
            return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

        def light(hex_color):
            red, green, blue = channel(hex_color[1:3]), channel(hex_color[3:5]), channel(hex_color[5:7])
            return 0.2126 * red + 0.7152 * green + 0.0722 * blue

        css = (ROOT / "web/css/colors.css").read_text(encoding="utf-8")
        colors = dict(re.findall(r"--(ground|paper|chosen|greek|luck|quiet):\s*(#[0-9a-fA-F]{6})", css))
        ratio = (light(colors["paper"]) + 0.05) / (light(colors["ground"]) + 0.05)
        self.assertGreaterEqual(ratio, 7)

    def test_v02_hebrew_is_a_fifth_larger(self):
        css = (ROOT / "web/css/type.css").read_text(encoding="utf-8")
        self.assertIn("font-size: 1.2em", css)
        self.assertIn("line-height: 1.9", css)
        self.assertNotIn("fonts.googleapis.com", css)

    def test_v04_hebrew_is_marked(self):
        import subprocess

        script = "const {markHebrew}=require('./web/js/rtl.js'); const html=markHebrew('God said בראשית there'); if(!html.includes('lang=\"he\"')||!html.includes('dir=\"rtl\"')) process.exit(1);"
        result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_p05_the_door_is_readable_without_script(self):
        html = (ROOT / "web/index.html").read_text(encoding="utf-8")
        self.assertNotIn("<script", html)
        self.assertIn("What did they say", html)
        self.assertIn("code 1, data 0", html)
        for page in ("land.html", "word.html", "bridge.html", "answer.html", "visions.html", "know.html"):
            self.assertTrue((ROOT / "web" / page).exists(), page)

    def test_r04_both_numbers_are_on_the_page(self):
        from release.version import show

        self.assertEqual(show(), "code 1, data 0")
        self.assertIn(show(), (ROOT / "web/index.html").read_text(encoding="utf-8"))

    def test_q01_no_orphan_and_no_loop(self):
        folder = ROOT / "book" / "atoms"
        order = "S X B C T K G P A V E Q R".split()
        atoms, needs, starts = [], {}, {}
        for track in order:
            for line in (folder / f"{track}.txt").read_text(encoding="utf-8").splitlines():
                if not line.strip() or line.startswith("@ "):
                    continue
                fields = [part.strip() for part in line.split(" | ")]
                self.assertEqual(len(fields), 9, line)
                ident, raw = fields[0], fields[4].split()
                start = "*" in raw or raw == ["-"]
                need = [n for n in raw if n not in "-*"]
                atoms.append(ident)
                needs[ident] = set(need)
                starts[ident] = start
        self.assertEqual(len(atoms), len(set(atoms)))
        known = set(needs)
        for ident, want in needs.items():
            self.assertTrue(want <= known, f"{ident} needs {want - known}")
        done = set()
        while len(done) < len(needs):
            ready = [i for i in needs if i not in done and needs[i] <= done]
            self.assertTrue(ready, "loop among " + " ".join(sorted(set(needs) - done)))
            done.update(ready)
        callers = {i: [] for i in needs}
        for ident, want in needs.items():
            for need in want:
                callers[need].append(ident)
        for ident, want in needs.items():
            if not starts[ident] and not callers[ident]:
                self.fail(f"nothing calls {ident}")

    def test_q02_no_file_over_five_hundred_lines(self):
        longest, name = 0, ""
        for folder in ("src", "web", "tests", "release"):
            for path in (ROOT / folder).rglob("*"):
                if path.suffix not in {".py", ".js", ".css", ".sql", ".md", ".html", ".json"}:
                    continue
                count = path.read_text(encoding="utf-8").count("\n")
                if count > longest:
                    longest, name = count, str(path.relative_to(ROOT))
                self.assertLessEqual(count, 500, path)
        self.assertTrue(name)

    def test_q03_a_planted_copy_is_found(self):
        def bodies(text):
            found = []
            for node in ast.walk(ast.parse(text)):
                if isinstance(node, ast.FunctionDef) and node.end_lineno - node.lineno + 1 >= 5:
                    found.append(ast.dump(ast.Module(body=node.body, type_ignores=[])))
            return found

        planted = "def one(x):\n    return x + 1\n    return x\n    return x\n    return x\n\ndef two(x):\n    return x + 1\n    return x\n    return x\n    return x\n"
        self.assertGreater(len(bodies(planted)), len(set(bodies(planted))))
        seen = {}
        for path in (ROOT / "src").rglob("*.py"):
            for body in bodies(path.read_text(encoding="utf-8")):
                self.assertNotIn(body, seen, path)
                seen[body] = path


if __name__ == "__main__":
    unittest.main(verbosity=2)
