"""Atoms R-01 to R-13: what a stranger reads first, the two numbers, the parcels, the one way out and the way back, and the yes of a person. Nothing here leaves this machine."""

import contextlib
import io
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from release import __main__ as whole
from release import checklist, data_release, pins_update, site_release, tested, version
from src.data import fetch, number
from src.data.store import connect
from src.serve import how, routes, shell
from tests.alone import Alone

ROOT = Path(__file__).resolve().parents[1]
READ = (ROOT / "README.md").read_text(encoding="utf-8")


def quiet(line):
    """Nobody reads this"""


class Papers(unittest.TestCase):
    def test_R01_no_claim_without_a_test_behind_it(self):
        works = READ.split("## What works today")[1].split("\n## ")[0]
        rows = re.findall(r"^\| ([^|]+) \| `(tests/[\w.]+)` \|$", works, re.M)
        self.assertEqual(len(rows), works.count("\n| ") - 2)  # every line but the two of the head
        for what, at in rows:
            self.assertRegex((ROOT / at).read_text(encoding="utf-8"), r"def test_|test\(\"", what)
        for path in re.findall(r"\]\(([^)#:]+)\)|`((?:docs|tests|src|bin|web|tools|book|release)/[\w./]*)`", READ):
            self.assertTrue((ROOT / (path[0] or path[1])).exists(), path)
        for program in re.findall(r"python3 -m ([\w.]+)", READ + (ROOT / "INSTALL.md").read_text(encoding="utf-8")):
            at = ROOT / program.replace(".", "/")
            self.assertTrue(at.with_suffix(".py").exists() or (at / "__main__.py").exists(), program)
        self.assertIn(f"Look at {len(list((routes.WEB / 'exhibits').glob('*.json')))} single things", works)
        self.assertIn("## What it is not", READ)
        self.assertLess(READ.index("INSTALL.md"), READ.index("## What works today"))  # how to start comes before everything else

    def test_R08_every_mended_mistake_is_dated_and_kept(self):
        rows = how.markdown("CORRECTIONS.md")
        days = [row[0] for row in rows]
        self.assertTrue(all(re.fullmatch(r"20\d\d-\d\d-\d\d", day) for day in days) and all(all(row) and len(row) == 4 for row in rows))
        was = subprocess.run(["git", "show", "HEAD:CORRECTIONS.md"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        for line in (line for line in was.splitlines() if line.startswith("| 20")):
            self.assertIn(line.split(" | ")[1], (ROOT / "CORRECTIONS.md").read_text(encoding="utf-8"))  # nothing is taken out without a word
        self.assertRegex(how.page().decode(), r"If a page is wrong, <a href=\"https://[^\"]+/issues\">say so here</a>")

    def test_R09_the_ledger_says_what_why_and_how(self):
        rows = how.markdown("LEDGER.md")
        self.assertGreater(len(rows), 15)
        self.assertTrue(all(len(row) == 3 and all(row) for row in rows))
        self.assertEqual(len({row[0] for row in rows}), len(rows))
        whole_of_it = (ROOT / "LEDGER.md").read_text(encoding="utf-8")
        for known in ("phone", "screen reader", "by hand", "voice"):  # what this program could not do for itself
            self.assertIn(known, whole_of_it)

    def test_R12_every_line_is_signed_by_a_person(self):
        self.assertGreaterEqual(len(checklist.lines()), 10)
        self.assertEqual(len(checklist.unsigned()), len([one for one in checklist.lines() if not one["who"]]))
        with tempfile.TemporaryDirectory() as room:
            at = Path(room) / "list.md"
            head = "| What | How | Signed | Day |\n| --- | --- | --- | --- |\n"
            for text, left in ((head + "| One | so | ab | 2027-01-03 |\n", []), (head + "| One | so | ab | |\n| Two | so | | 2027-01-03 |\n", ["One", "Two"]), (head, ["the checklist is empty"]), (head + "| One | so | ab | soon |\n", ["One"])):
                at.write_text(text, encoding="utf-8")
                self.assertEqual(checklist.unsigned(at), left)


class Numbers(unittest.TestCase):
    def test_R04_both_numbers_on_every_page(self):
        line = f"Program {version.CODE}, data {version.DATA}."
        self.assertEqual(version.line(), line, "The data of this device is not the data this program goes with")
        with contextlib.closing(connect(readonly=True)) as db:
            pages = [routes.first(db, {}), routes.first(db, {"verse": "Gen.2.22"}), routes.file("/how.html")[1], routes.file("/help.html")[1]]
            self.assertEqual(number.count(db, fetch.home() / "links"), version.DATA)  # counted again, row by row
        for page in pages:
            self.assertIn(line, page.decode())
            self.assertNotIn(b"<!-- edition -->", page)
            self.assertIn(f'data-book="{shell.release()}-program-', page.decode())  # the browser drops what it kept of an older book
        self.assertEqual(version.line(Path("/nowhere")), f"Program {version.CODE}, data not numbered.")

    def test_R04_one_changed_letter_is_another_number(self):
        with tempfile.TemporaryDirectory() as room, contextlib.closing(connect(Path(room) / "small.db")) as db:
            (Path(room) / "links").mkdir()
            db.execute("INSERT INTO verse VALUES ('Gen.1.1', 1, 'Gen', 1, 1, 'hebrew', 'Gen.1.1', '')")
            first = number.count(db, Path(room) / "links")
            db.execute("UPDATE verse SET mark = 'x'")
            second = number.count(db, Path(room) / "links")
            (Path(room) / "links" / "a.json").write_text('{"a": 0.30000000000000004}')
            third = number.count(db, Path(room) / "links")
            (Path(room) / "links" / "a.json").write_text('{"a": 0.3}')  # the same number, written by another phone
            self.assertEqual(number.count(db, Path(room) / "links"), third)
            self.assertEqual(len({first, second, third}), 3)


class Parcels(unittest.TestCase):
    def test_R05_a_fresh_phone_runs_from_the_pack(self):
        with tempfile.TemporaryDirectory() as room, contextlib.closing(connect(readonly=True)) as db:
            pack, home = Path(room) / "pack", Path(room) / "phone"
            size, _ = data_release.pack(pack, db, fetch.home() / "links")
            self.assertLess(size, 90_000_000)
            self.assertTrue(all(at.stat().st_size <= data_release.LARGEST for at in pack.rglob("*")))
            self.assertTrue({"Gen.json.gz", "Rev.json.gz", "rest.json.gz"} <= {at.name for at in (pack / "parcels").iterdir()})
            with mock.patch.dict("os.environ", {"HEBREW_BOOK_HOME": str(home)}):
                home.mkdir()
                self.assertEqual(data_release.take(pack, say=quiet), version.DATA)
                with contextlib.closing(connect(readonly=True)) as fresh:
                    self.assertEqual(fresh.execute("PRAGMA foreign_key_check").fetchall(), [])
                    self.assertEqual(fresh.execute("SELECT count(*) FROM search").fetchone()[0], db.execute("SELECT count(*) FROM search").fetchone()[0])
                    self.assertIn(20, [found["number"] for found in routes.find(fresh, "eve ate an apple")["claims"]])
                before = (home / "book.db").read_bytes()
                at = pack / "parcels" / "Ruth.json.gz"  # one parcel damaged on the way
                whole_parcel = at.read_bytes()
                at.write_bytes(whole_parcel[:-9] + b"somewhere")
                with self.assertRaises(fetch.HashMismatch):
                    data_release.take(pack, say=quiet)
                self.assertTrue((home / "book.db").read_bytes() == before and not list(home.glob("tmp*")))  # what was there is still there
                with self.assertRaisesRegex(fetch.HashMismatch, "hebrew load"):
                    data_release.take(pack, say=quiet, wanted="another")
            with contextlib.closing(Alone({"HEBREW_BOOK_HOME": str(home)})) as phone:
                at.write_bytes(whole_parcel)
                self.assertIn("The book is ready", phone.run("bin/hebrew", "load", str(pack)))
                self.assertIn("No network is needed", phone.run("bin/hebrew", "doctor"))  # no text was downloaded, and none is missed
                phone.start()
                self.assertEqual(phone.read("/data/verse/Gen.2.22.json")["name"], "Genesis 2:22")


class Out(unittest.TestCase):
    """The site goes to a repository in a folder here, played as the free host"""

    def setUp(self):
        room = tempfile.TemporaryDirectory()
        self.addCleanup(room.cleanup)
        self.home, self.host, self.made = Path(room.name) / "home", str(Path(room.name) / "host.git"), 0
        self.home.mkdir()
        subprocess.run(["git", "init", "-q", "--bare", self.host], check=True)
        for one in (mock.patch.dict("os.environ", {"HEBREW_BOOK_HOME": str(self.home)}), mock.patch.object(tested, "passed", lambda root=None: {"tests": 1}), mock.patch.object(number, "read", lambda folder: version.DATA),
                    mock.patch.object(checklist, "unsigned", lambda at=None: []), mock.patch.object(site_release.time, "strftime", self.clock)):
            one.start()
            self.addCleanup(one.stop)

    def clock(self, form, _=None):
        """Each release a second later than the last"""
        return form.replace("%Y%m%d-%H%M%S", f"20270101-0000{self.made:02}")

    def site(self, out):
        self.made += 1
        out.mkdir(parents=True)
        (out / "index.html").write_text(f"site {self.made}")
        (out / "data.json").write_text(f"data {self.made}")
        return 2, 20, []

    def shown(self, file="index.html", branch="site"):
        return subprocess.run(["git", "show", f"{branch}:{file}"], cwd=self.host, capture_output=True, text=True, check=False).stdout

    def tags(self):
        return subprocess.run(["git", "tag"], cwd=self.host, capture_output=True, text=True, check=True).stdout.split()

    def publish(self):
        return site_release.out(self.host, "site", make=self.site, say=quiet)

    def test_R06_red_tests_block_it(self):
        for what, held, says in ((tested, {"passed": lambda root=None: None}, "tests have not passed"), (number, {"read": lambda folder: "other"}, "data on this machine"), (checklist, {"unsigned": lambda at=None: ["A line"]}, "A line")):
            with mock.patch.multiple(what, **held), self.assertRaisesRegex(site_release.Refused, says):
                self.publish()
        self.assertEqual((self.made, self.tags()), (0, []))  # nothing was built and nothing went out
        self.publish()
        self.assertEqual((self.shown(), json.loads(self.shown("edition.json"))["data"]), ("site 1", version.DATA))

    def test_R06_it_never_touches_a_branch_it_did_not_make(self):
        other = self.home / "other"
        for words in (["init", "-q", "-b", "site", str(other)], ["-C", str(other), "-c", "user.name=a", "-c", "user.email=a@b", "commit", "-q", "--allow-empty", "-m", "mine"], ["-C", str(other), "push", "-q", self.host, "site"]):
            subprocess.run(["git", *words], check=True, capture_output=True)
        with self.assertRaisesRegex(site_release.Refused, "did not make"):
            self.publish()
        for branch in ("main", "claude/anything"):
            with self.assertRaisesRegex(site_release.Refused, "holds the book itself"):
                site_release.out(self.host, branch, make=self.site, say=quiet)

    def test_R07_the_last_three_are_kept_and_one_command_goes_back(self):
        for _ in range(5):
            self.publish()
        self.assertEqual((self.shown(), len(self.tags())), ("site 5", 3))
        for left in (4, 3):
            site_release.back(self.host, "site", say=quiet)
            self.assertEqual((self.shown(), self.shown("data.json")), (f"site {left}", f"data {left}"))  # pages and data of the same day
        with self.assertRaisesRegex(site_release.Refused, "no release before"):
            site_release.back(self.host, "site", say=quiet)
        self.publish()
        self.assertEqual((self.shown(), len(self.tags())), ("site 6", 3))

    def test_R13_one_command_in_one_order(self):
        said, notes = [], self.home / "RELEASES.md"
        pack = lambda out, db, folder: (Path(out).mkdir(), (Path(out) / "list.json").write_text("{}"), (7, 1))[-1]  # noqa: E731
        with mock.patch.object(data_release, "pack", pack), mock.patch.object(whole, "connect", lambda readonly: io.StringIO()), mock.patch.object(whole, "NOTES", notes), mock.patch.object(site_release.out, "__defaults__", (self.site, print, "site")), \
                mock.patch.object(whole.note, "__defaults__", (notes,)):
            tag = whole.release(self.host, "site", "data", say=said.append)
            self.assertEqual([line.split()[0] for line in said], ["Packed:", "1", "2", "Written"])
            self.assertEqual((self.shown(), self.shown("list.json", "data")), ("site 1", "{}"))
            self.assertIn(f"| {version.CODE} | {version.DATA} | {tag} | 1 |", notes.read_text())
            with mock.patch.object(tested, "passed", lambda root=None: None), self.assertRaisesRegex(site_release.Refused, "tests"):
                whole.release(self.host, "site", "data", say=said.append)
        self.assertEqual(len(said), 4)


class Pins(unittest.TestCase):
    NEW = "a" * 40

    def setUp(self):
        room = tempfile.TemporaryDirectory()
        self.addCleanup(room.cleanup)
        self.home = Path(room.name)
        (self.home / "links").mkdir()
        (self.home / "counts.json").write_text('{"Hebrew verses": 23213, "Margin readings": 1260}')
        (self.home / "links" / "numbers.json").write_text('{"stored": {"verse H": 15746}, "axes": {"a": 1}}')
        for row in fetch.PINS:
            at = fetch.place(row, self.home / "sources")
            at.parent.mkdir(parents=True, exist_ok=True)
            at.write_text("old")
        for one in (mock.patch.dict("os.environ", {"HEBREW_BOOK_HOME": str(self.home)}), mock.patch.object(fetch, "_stream", self.stream)):
            one.start()
            self.addCleanup(one.stop)

    def stream(self, row, dest, url=None):
        part = dest.with_name(dest.name + ".part")
        part.write_text(f"new {row['commit'][:3]}")
        return part

    def build(self, room, pins):
        (room / "links").mkdir()
        (room / "links" / "data.txt").write_text("abcdefabcdef\n")
        (room / "counts.json").write_text('{"Hebrew verses": 23213, "Margin readings": 1261}')
        (room / "links" / "numbers.json").write_text('{"stored": {"verse H": 15750}, "axes": {"a": 2}}')
        self.pins = json.loads(pins.read_text())

    def test_R10_a_person_says_yes_to_each_number_that_moves(self):
        said = []
        found = pins_update.attempt("openscriptures/morphhb", self.NEW, build=self.build, say=said.append)
        self.assertEqual(found["moved"], [("text / Margin readings", 1260, 1261), ("links / stored / verse H", 15746, 15750)])
        self.assertEqual(said[-1], "2 numbers move. Nothing was changed.")
        changed = [row for row, was in zip(self.pins, fetch.PINS, strict=True) if row != was]
        self.assertTrue(changed and {row["repository"] for row in changed} == {"openscriptures/morphhb"} and {row["bytes"] for row in changed} == {7})
        self.assertTrue(all(fetch.place(row, self.home / "sources").read_text() == "old" for row in fetch.PINS))  # the room shared the files, and left them as they were
        pins, edition = self.home / "pins.json", self.home / "version.py"
        edition.write_text('CODE = "1"\nDATA = "000000000000"  # kept\n')
        asked = iter(["yes", "no", "yes", "yes"])
        accept = lambda commit=self.NEW: pins_update.accept("openscriptures/morphhb", commit, ask=lambda line: next(asked), say=quiet, pins=pins, edition=edition)  # noqa: E731
        self.assertFalse(accept())
        self.assertFalse(pins.exists())
        self.assertTrue(accept())
        self.assertEqual((json.loads(pins.read_text()), edition.read_text()), (self.pins, 'CODE = "1"\nDATA = "abcdefabcdef"  # kept\n'))
        with self.assertRaisesRegex(ValueError, "Try this one first"):
            accept("b" * 40)
        for repository, commit in (("somebody/else", self.NEW), ("openscriptures/morphhb", "main")):
            with self.assertRaises(ValueError):
                pins_update.attempt(repository, commit, build=self.build, say=quiet)


if __name__ == "__main__":
    unittest.main()
