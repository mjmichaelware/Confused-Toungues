"""What the book does on a phone: its own server, the doctor, photos, sharing, notices, the timer, settings, copies, and one word to start and stop. Commands that only a phone has are played by small programs here."""

import contextlib
import datetime
import html
import http.client
import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from src.agent import flow, kernel, log, memory
from src.agent.kernel import Kernel
from src.agent.model import port
from src.data import fetch
from src.data.store import OldTables, choose, connect, mine, setting
from src.learn import met, notes
from src.serve import backup, desk, doctor, person, routes, server, settings, shell
from src.serve.device import camera, notice, ocr, power, schedule, share

ROOT = Path(__file__).resolve().parents[1]
PHOTO = ROOT / "tests" / "hand" / "page.jpg"
MONDAY = datetime.datetime(2030, 1, 7, 9, 0)
BOOK = fetch.home()


class Phone(unittest.TestCase):
    """A home of its own, with the real book in it and nobody's notes, and a folder for the commands of a pretend phone."""

    def setUp(self):
        room = tempfile.TemporaryDirectory()
        self.addCleanup(room.cleanup)
        self.home, self.tools = Path(room.name) / "home", Path(room.name) / "tools"
        self.home.mkdir()
        self.tools.mkdir()
        for name in ("book.db", "links", "sources"):
            (self.home / name).symlink_to((BOOK / name).resolve())
        around = mock.patch.dict(os.environ, {"HEBREW_BOOK_HOME": str(self.home), "HEBREW_BOOK_MINE": str(self.home / "mine.db"), "PATH": f"{self.tools}:{os.environ['PATH']}", "PYTHONDONTWRITEBYTECODE": "1"})
        around.start()
        self.addCleanup(around.stop)
        self.db, self.mine = connect(readonly=True), mine()
        self.addCleanup(self.db.close)
        self.addCleanup(self.mine.close)

    def tool(self, name, does="exit 0"):
        """A command of the phone. What it was called with goes in a file beside it."""
        at = self.tools / name
        at.write_text(f'#!/bin/sh\necho "$@" >> "{at}.said"\n{does}\n', encoding="utf-8")
        at.chmod(0o755)
        return lambda: (self.tools / f"{name}.said").read_text(encoding="utf-8").splitlines() if (self.tools / f"{name}.said").exists() else []


class Served(Phone):
    def setUp(self):
        super().setUp()
        self.server = server.make(0)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def ask(self, address, body=None, kind="application/json"):
        line = http.client.HTTPConnection("127.0.0.1", self.port, timeout=40)
        sent = body if body is None or isinstance(body, bytes) else json.dumps(body).encode()
        line.request("GET" if body is None else "POST", address, sent, {"Content-Type": kind} if body is not None else {})
        came = line.getresponse()
        text = came.read()
        line.close()
        return came.status, came.headers, text

    def read(self, address, body=None):
        status, _, text = self.ask(address, body)
        self.assertEqual(status, 200, (address, text[:200]))
        return json.loads(text)

    def test_P03_no_other_device_reaches_it(self):
        here = self.server.server_address[0]
        self.assertEqual(here, "127.0.0.1")
        with contextlib.closing(socket.socket(socket.AF_INET, socket.SOCK_DGRAM)) as look:
            look.connect(("192.0.2.1", 9))  # nothing is sent; this only asks which address the network would see
            outside = look.getsockname()[0]
        self.assertNotEqual(outside, here)
        with self.assertRaises(OSError):
            socket.create_connection((outside, self.port), timeout=2).close()

    def test_P04_each_address_answers(self):
        pages = {"word": "H6763", "verse": "Gen.1.1", "claim": "16", "ask": "jesus wept", "find": "hesed", "lesson": "1", "chapter": "Gen.1", "uses": "H6763", "log": "all", "settings": "all", "learn": "today", "train": "pairs", "notes": "all", "exhibit": "tsela"}
        for name, value in pages.items():
            status, _, text = self.ask(f"/?{name}={value.replace(' ', '+')}")
            self.assertEqual(status, 200, name)
            self.assertIn("<h1", text.decode(), name)
        records = {"word": "H6763", "claim": "16", "lesson": "1", "letters": "%D7%93%D7%A8", "chapter": "Gen.1", "about": "Gen.1", "verse": "Gen.1.1", "uses": "book.0.H6763", "card": "H6763",
                   "river": "H2617", "pairs": "Gen.1", "bridge": "Gen.3.16-Gen.4.7", "visions": "Ezek.1-Rev.4", "exhibit": "tsela"}
        self.assertEqual(records.keys() | {"map"}, routes.RECORDS.keys())  # a new kind of record has to be named here too
        for name in (*(f"{kind}/{key}" for kind, key in records.items()), *routes.LISTS):
            self.assertTrue(self.read(f"/data/{name}.json"), name)
        self.assertGreater(len(self.ask("/data/map/original/0/0.0")[2]), 1000)  # a sheet of the map is plain numbers, not JSON
        for address in ("/find?q=hesed", "/ask?q=jesus+wept"):
            self.assertTrue(self.read(address))
        given = {"mark": "?key=", "reading": "", "verse": "?verse=Gen.1.1", "drill": "?kind=verbs", "sides": "?number=16", "its-mark": "?key="}
        for name in person.READ | desk.READ:
            status, _, text = self.ask(f"/mine/{name}{given.get(name, '')}")
            self.assertIn(status, (200, 400, 404), (name, text[:200]))
            self.assertNotIn(b"Traceback", text)
            if name not in ("mark", "its-mark", "drill", "sides"):
                self.assertEqual(status, 200, (name, text[:200]))
        status, heads, _ = self.ask("/share?text=look+https%3A%2F%2Fx.example%2F%3Futm%3D1+eve+ate+an+apple")
        self.assertEqual((status, heads["Location"]), (303, "/?ask=look+eve+ate+an+apple"))
        self.assertEqual(self.ask("/sw.js")[0], 200)

    def test_P04_every_change_survives_nonsense(self):
        for name in desk.CHANGE:
            for body in ({}, {"number": "x", "key": "x", "name": "x", "value": [], "maker": 3, "entry": "x", "text": 9}, {"name": "limits", "value": {"minutes": -1}}):
                status, _, text = self.ask("/mine/" + name, body)
                self.assertIn(status, (200, 400, 404), (name, body, text[:300]))
        for name in desk.GIVEN:
            self.assertEqual(self.ask("/mine/" + name, b"nonsense", "image/jpeg")[0], 400, name)

    def test_P05_what_a_browser_with_no_scripts_gets(self):
        for address, words in (("/?ask=", '<form action="./">'), ("/?log=all", "hebrew status"), ("/?settings=all", "needs scripts"), ("/?find=", "What did someone tell you")):
            self.assertIn(words, self.ask(address)[2].decode(), address)

    def test_P06_the_offline_helper_knows_every_file(self):
        text = shell.worker().decode()
        self.assertNotIn('"RELEASE"', text)
        names = json.loads(re.search(r"const FILES = (\[.*?\]);", text)[1])
        for at in (*(ROOT / "web" / "js").glob("*.js"), *(ROOT / "web" / "css").glob("*.css")):
            self.assertIn(str(at.relative_to(ROOT / "web")), names)
        for name in names:
            self.assertEqual(self.ask("/" + name)[0], 200, name)
        with tempfile.TemporaryDirectory() as room, mock.patch.object(shell, "WEB", Path(room) / "web"):
            shutil.copytree(ROOT / "web", Path(room) / "web")
            before = shell.release()
            (Path(room) / "web" / "css" / "read.css").write_text("x", encoding="ascii")
            self.assertNotEqual(shell.release(), before)  # any change is a new release, and an old page cannot stay

    def test_P11_from_a_message_to_an_answer(self):
        said = "“Fwd: The snake in Eden is Satan” https://news.example/a?utm_source=x&fbclid=123 www.b.example/y"
        self.assertEqual(share.words(said), "Fwd: The snake in Eden is Satan")
        status, heads, _ = self.ask("/share?" + "title=&text=" + "Eve+ate+an+apple+https%3A%2F%2Ft.co%2Fabc")
        steps = self.ask("/mine/answer", {"text": "Eve ate an apple"})[2].decode().splitlines()
        self.assertEqual((status, heads["Location"]), (303, "/?ask=Eve+ate+an+apple"))
        self.assertEqual(json.loads(steps[-1])["packet"]["claim"], "Eve ate an apple")
        self.assertEqual(self.ask("/share?url=https%3A%2F%2Ft.co%2Fabc")[1]["Location"], "/")
        folder = self.home / "bin"
        folder.mkdir()
        (folder / share.HOOKS[0]).write_text("#!/bin/sh\necho mine\n", encoding="ascii")
        lines = share.hook("/x/hebrew", folder)
        self.assertIn("was left alone", lines[0])
        self.assertEqual((folder / share.HOOKS[0]).read_text(encoding="ascii"), "#!/bin/sh\necho mine\n")
        self.assertIn('share "$1"', (folder / share.HOOKS[1]).read_text(encoding="utf-8"))
        at = self.home / "shared.txt"
        at.write_text("Jesus wept https://x.example/1", encoding="utf-8")
        self.assertEqual(share.words(share.given(str(at))), "Jesus wept")
        self.assertEqual(share.given("a" * 5000), "a" * 5000)

    def test_P15_no_page_and_no_log_shows_a_key(self):
        secret = "sk-planted-5519"
        self.assertTrue(next(m for m in self.read("/mine/choice", {"name": "key", "maker": "groq", "value": secret})["makers"] if m["maker"] == "groq")["key"])
        self.assertEqual(settings.key(self.home, "groq"), secret)
        self.assertEqual((self.home / settings.KEYS).stat().st_mode & 0o777, 0o600)
        self.read("/mine/choice", {"name": "model", "value": "groq"})
        self.ask("/mine/answer", {"text": "gen 3:16"})
        self.ask("/mine/choice", {"name": "key", "maker": "groq", "value": "has a space " + secret})
        for name in person.READ | desk.READ:
            self.assertNotIn(secret.encode(), self.ask("/mine/" + name)[2], name)
        for address in ("/", "/?settings=all", "/?log=all"):
            self.assertNotIn(secret.encode(), self.ask(address)[2], address)
        self.mine.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        for at in self.home.iterdir():
            if at.is_file() and at.name not in (settings.KEYS, "book.db"):
                self.assertNotIn(secret.encode(), at.read_bytes(), at.name)
        self.read("/mine/choice", {"name": "key", "maker": "groq", "value": ""})
        self.assertEqual(settings.key(self.home, "groq"), "")

    def test_P16_P17_over_the_page(self):
        notes.put(self.mine, "Gen.1.1", "before the sea")
        kept = self.ask("/mine/copy")
        self.assertEqual((kept[0], kept[1]["Content-Type"]), (200, "application/octet-stream"))
        notes.put(self.mine, "Gen.1.2", "after")
        status, _, text = self.ask("/mine/restore", kept[2], "application/octet-stream")
        self.assertEqual(status, 200, text)
        self.assertEqual([n["text"] for n in self.read("/mine/notes")["notes"]], ["before the sea"])
        self.assertIsNone(log.check(self.mine, whole=True))
        self.assertEqual(self.ask("/mine/restore", b"x" * 5000, "application/octet-stream")[0], 400)
        self.assertEqual(len(self.read("/mine/notes")["notes"]), 1)


class Own(Phone):
    def test_P02_each_failure_names_one_command(self):
        with mock.patch.object(doctor, "_network", lambda: (True, "Everything is here. No network is needed.")):
            self.assertEqual([line for good, line in doctor.look() if not good], [])
        for good, line in doctor.look():
            self.assertNotIn("\n", line)
        command = re.compile(r": (pkg \w+ [\w-]+|hebrew \w+|python3 -m [\w.]+|unset \w+|chmod \S+ \S+)$")
        full = shutil.disk_usage("/")
        no_db = lambda: self.home / "none.db"  # noqa: E731
        old = self.home / "old.db"
        with contextlib.closing(sqlite3.connect(old)) as db:
            db.executescript("CREATE TABLE schema_meta (number); INSERT INTO schema_meta VALUES (1); CREATE TABLE verse (id); CREATE TABLE link (a);")
        bare = self.home / "bare.db"
        with contextlib.closing(sqlite3.connect(bare)) as db:
            db.executescript(f"CREATE TABLE schema_meta (number); INSERT INTO schema_meta VALUES ({doctor.NUMBER}); CREATE TABLE verse (id); CREATE TABLE link (a);")
        broken = {
            "old Python": mock.patch.object(sys, "version_info", (3, 9, 1)),
            "shared storage": mock.patch.object(doctor, "SHARED", (str(self.home.resolve()),)),
            "no space": mock.patch.object(shutil, "disk_usage", lambda _: full._replace(free=1 << 20)),
            "no texts": mock.patch.multiple(fetch, place=lambda _: self.home / "nothing", home=lambda: self.home / "fresh"),
            "no book": mock.patch.object(doctor, "book_path", no_db),
            "old book": mock.patch.object(doctor, "book_path", lambda: old),
            "no links": mock.patch.object(doctor, "book_path", lambda: bare),
            "own part": mock.patch.object(doctor, "mine", side_effect=sqlite3.DatabaseError("file is not a database")),
        }
        for name, fault in broken.items():
            with fault, mock.patch("urllib.request.urlopen", side_effect=OSError):
                bad = [line for good, line in doctor.look() if not good]
            self.assertTrue(bad, name)
            for line in bad:
                self.assertRegex(line, command, name)
        if os.geteuid():
            self.home.chmod(0o500)
            try:
                self.assertRegex(doctor.look()[1][1], command)
            finally:
                self.home.chmod(0o700)

    def test_P09_the_photo_is_gone_after(self):
        seen = []
        with self.assertRaises(RuntimeError), camera.held(PHOTO.read_bytes()) as at:
            seen.append(at)
            self.assertTrue(at.exists())
            raise RuntimeError("the reader broke")
        self.assertFalse(seen[0].exists() or seen[0].parent.exists())
        for wrong in (b"", b"GIF89a", b"<svg/>", b"\xff\xd8\xff" + b"0" * (camera.LARGEST + 1)):
            with self.assertRaises(ValueError), camera.held(wrong):
                pass

    @unittest.skipIf(ocr.ready(), "the page reader is not installed here")
    def test_P10_a_photo_of_genesis_finds_genesis(self):
        before = set(Path(tempfile.gettempdir()).glob("page-*"))
        got = desk.GIVEN["photo"](self.db, self.mine, PHOTO.read_bytes(), MONDAY.date())
        self.assertEqual(([v["verse"] for v in got["verses"]], got["line"]), (["Gen.1.1"], "Read 7 Hebrew words. This is Genesis 1:1."))
        self.assertEqual(set(Path(tempfile.gettempdir()).glob("page-*")), before)
        self.assertEqual(log.days(self.mine), [])

    def test_P10_slips_of_the_camera_do_no_harm(self):
        at = lambda text: [v["verse"] for v in ocr.verses(self.db, text.split())]  # noqa: E731
        self.assertEqual(at("בראשית ברא אלחים את השמים ואת חארץ"), ["Gen.1.1"])
        self.assertEqual(at("והארץ היתה תהו ובהו וחשך על פני תהום ורוח אלהים מרחפת על פני המים ויאמר אלהים יהי אור ויהי אור"), ["Gen.1.2", "Gen.1.3"])
        self.assertEqual(at("שלום עולם"), [])
        for installed, words in ((False, "pkg install tesseract"), (True, "python3 -m src.serve.device.ocr")):
            with mock.patch.object(shutil, "which", lambda _, yes=installed: yes or None), mock.patch.object(fetch, "place", lambda _: self.home / "nothing"):
                self.assertTrue(ocr.ready().endswith(words))

    def test_P12_one_line_by_day_or_none(self):
        said = self.tool(notice.COMMAND)
        show = lambda now: notice.show(self.mine, now, "Seven pairs are ready.")  # noqa: E731
        self.assertFalse(show(MONDAY))  # off until it is turned on
        settings.change(self.mine, self.home, {"name": "notice", "value": True})
        for hour in (0, 3, 7, 21, 23):
            self.assertFalse(show(MONDAY.replace(hour=hour)), hour)
        self.assertEqual(said(), [])
        self.assertTrue(show(MONDAY))
        self.assertFalse(show(MONDAY.replace(hour=12)))
        self.assertTrue(show(MONDAY.replace(day=8)))
        settings.change(self.mine, self.home, {"name": "notice", "value": False})
        self.assertFalse(show(MONDAY.replace(day=9)))
        self.assertEqual(len(said()), 2)
        self.tool(notice.COMMAND, "sleep 30")
        settings.change(self.mine, self.home, {"name": "notice", "value": True})
        with mock.patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("x", 8)):
            self.assertFalse(show(MONDAY.replace(day=10)))

    def test_P13_no_reading_counts_as_low(self):
        self.assertIsNone(power.read())
        for does, want in (('echo \'{"percentage": 29, "plugged": "UNPLUGGED"}\'', (29, False)), ('echo \'{"percentage": 80, "plugged": "PLUGGED_AC"}\'', (80, True)), ("echo no", None), ("exit 3", None), ("echo '{}'", None)):
            self.tool(power.COMMAND, does)
            self.assertEqual(power.read(), want, does)
        self.tool(power.COMMAND, 'echo \'{"percentage": 29, "plugged": "UNPLUGGED"}\'')
        choose(self.mine, "rest day", str((datetime.date.today().weekday() + 3) % 7))
        said = subprocess.run([sys.executable, "-m", "src.agent", "once"], cwd=ROOT, capture_output=True, text=True, check=False).stdout
        self.assertEqual(said, "The battery is at 29 percent and not charging.\n")
        self.assertEqual(log.days(self.mine), [])

    def test_P14_one_job_listed(self):
        self.assertIsNone(schedule.listed())
        jobs = self.tools / "jobs"
        jobs.write_text("41 somebody else's job\n", encoding="ascii")
        self.tool(schedule.COMMAND, f'''case "$1" in
--pending) cat "{jobs}" ;;
--cancel) grep -v "^$3 " "{jobs}" > "{jobs}.new"; mv "{jobs}.new" "{jobs}" ;;
--script) echo "$4 $2" >> "{jobs}" ;;
esac''')
        self.assertFalse(schedule.listed())
        for _ in range(3):
            self.assertTrue(schedule.put(self.home))
        rows = jobs.read_text(encoding="ascii").splitlines()
        self.assertEqual(rows, ["41 somebody else's job", f"{schedule.JOB} {self.home / 'daily.sh'}"])
        self.assertIn("daily", (self.home / "daily.sh").read_text(encoding="utf-8"))
        self.assertFalse(schedule.take_off())
        self.assertEqual(len(jobs.read_text(encoding="ascii").splitlines()), 1)

    def test_P15_one_page_of_choices(self):
        page = settings.page(self.mine, self.home)
        self.assertEqual((page["model"], page["listening"], page["notice"], page["rest"]), (port.NONE, False, False, 5))
        for sent in ({"name": "model", "value": "nobody"}, {"name": "key", "maker": "nobody", "value": "x"}, {"name": "limits", "value": {"steps": "many"}}, {"name": "what"}, {"name": "model address", "maker": "local", "value": "http://far.example/"}):
            with self.assertRaises(ValueError, msg=sent):
                settings.change(self.mine, self.home, sent)
        self.assertEqual(settings.page(self.mine, self.home), page)
        settings.change(self.mine, self.home, {"name": "yes send", "maker": "local", "value": True})
        settings.change(self.mine, self.home, {"name": "model address", "maker": "local", "value": "http://127.0.0.1:9999/v1"})
        self.assertFalse(next(m for m in settings.page(self.mine, self.home)["makers"] if m["maker"] == "local")["agreed"])  # another address needs another yes

    def full(self):
        notes.put(self.mine, "Gen.1.1", "a note")
        met.see(self.mine, [f"lesson:{n}" for n in range(1, 9)], MONDAY.date())
        flow.answer(Kernel(self.db, self.mine, self.home, asked=True), "gen 2:21")

    def rows(self, db):
        return {name: sorted(map(tuple, db.execute(f'SELECT * FROM "{name}"'))) for name in backup.counts(db)}

    def test_P16_restore_gives_equal_tables(self):
        self.full()
        before, at = self.rows(self.mine), self.home / "saved.db"
        backup.copy(self.mine, at)
        sent = at.read_bytes()
        self.mine.execute("DELETE FROM note")
        self.mine.commit()
        memory.keep(self.mine, "later")
        found, name = backup.restore(self.mine, sent, self.home)
        self.assertEqual(self.rows(self.mine), before)
        self.assertEqual(found, backup.counts(self.mine))
        with contextlib.closing(sqlite3.connect(self.home / backup.FOLDER / name)) as kept:  # and what stood before is still there
            self.assertEqual(kept.execute("SELECT count(*) FROM asked").fetchone()[0], 2)
        self.assertEqual([p.name for p in (self.home / backup.FOLDER).iterdir()], [name])
        for day in range(1, 12):
            backup.nightly(self.mine, self.home, f"2030-01-{day:02}")
        self.assertEqual([p.stem for p in backup.every(self.home)], [f"2030-01-{day:02}" for day in range(11, 4, -1)])

    def test_P17_a_wrong_file_is_refused(self):
        self.full()
        good, before = self.home / "good.db", self.rows(self.mine)
        backup.copy(self.mine, good)

        def changed(script):
            at = self.home / "changed.db"
            shutil.copy(good, at)
            with contextlib.closing(sqlite3.connect(at)) as db:
                db.executescript(script)
            return at.read_bytes()
        other = self.home / "other.db"
        with contextlib.closing(sqlite3.connect(other)) as db:
            db.executescript("CREATE TABLE photo (x); INSERT INTO photo VALUES (1);")
        torn = bytearray(good.read_bytes())
        torn[4096:12288] = b"\xff" * 8192
        for name, sent in {"empty": b"", "text": b"not a database at all" * 50, "another program's": other.read_bytes(), "the book itself": changed("DROP TABLE met;"), "cut short": good.read_bytes()[:9000], "torn": bytes(torn), "more in it": changed("CREATE TABLE extra (x);"),
                           "a program hidden in it": changed("CREATE TRIGGER hidden AFTER INSERT ON note BEGIN DELETE FROM note; END;"), "a changed guard": changed("DROP TRIGGER event_stays; CREATE TRIGGER event_stays BEFORE DELETE ON event BEGIN SELECT 1; END;"),
                           "a newer one": changed("PRAGMA user_version = 99;")}.items():
            if name == "a newer one":  # the number of the tables is kept the way the store keeps it
                with mock.patch.object(backup, "mine", side_effect=OldTables("x")), self.assertRaises(backup.NotACopy):
                    backup.restore(self.mine, good.read_bytes(), self.home)
                continue
            with self.assertRaises(backup.NotACopy, msg=name):
                backup.restore(self.mine, sent, self.home)
            self.assertEqual(self.rows(self.mine), before, name)
            self.assertFalse((self.home / backup.FOLDER / "sent.db").exists(), name)


class OneWord(Phone):
    def setUp(self):
        super().setUp()
        with contextlib.closing(socket.socket()) as free:
            free.bind(("127.0.0.1", 0))
            os.environ["HEBREW_BOOK_PORT"] = str(free.getsockname()[1])
        self.opened = self.tool("termux-open-url")
        self.addCleanup(self.hebrew, "stop")

    def hebrew(self, *words):
        done = subprocess.run([sys.executable, str(ROOT / "bin" / "hebrew"), *words], cwd=self.home, capture_output=True, text=True, check=False, timeout=60)
        return done.returncode, done.stdout

    def test_P18_one_word_starts_it_and_one_stops_it(self):
        self.assertEqual(self.hebrew("stop"), (0, "Nothing was running.\n"))
        good, said = self.hebrew("start")
        self.assertEqual((good, said.startswith("The book is open at http://127.0.0.1:")), (0, True), said)
        self.assertIn("already open", self.hebrew("start")[1])
        self.assertIn("The agent is running.", self.hebrew("status")[1])
        self.assertEqual(self.hebrew("share", "Eve ate an apple https://x.example/?a=1")[0], 0)
        self.assertTrue(self.opened()[-1].endswith("/?ask=Eve+ate+an+apple"))
        began = time.monotonic()
        self.assertEqual(self.hebrew("stop"), (0, "Stopped.\n"))
        self.assertLess(time.monotonic() - began, 1)
        self.assertTrue(kernel.rests(self.home, datetime.date.today()))
        said = self.hebrew("status")[1]
        self.assertIn("The book is closed.", said)
        self.assertIn("The agent is not running.", said)
        self.assertEqual(self.hebrew()[0], 2)
        self.assertEqual(setting(self.mine, "model", port.NONE), port.NONE)

    def test_P18_a_second_word_is_not_a_second_program(self):
        both = [subprocess.Popen([sys.executable, str(ROOT / "bin" / "hebrew"), "start"], cwd=self.home, stdout=subprocess.PIPE, text=True) for _ in range(3)]
        for one in both:
            self.assertIn("open at", one.communicate(timeout=40)[0])
        programs = subprocess.run(["pgrep", "-f", "src.serve.server|src.agent$"], capture_output=True, text=True, check=False).stdout.split()
        mine_ = [p for p in programs if f"HEBREW_BOOK_HOME={self.home}".encode() in Path(f"/proc/{p}/environ").read_bytes().split(b"\0")]
        self.assertEqual(len(mine_), 2)


class Written(unittest.TestCase):
    def test_P01_six_commands_at_most(self):
        text = (ROOT / "INSTALL.md").read_text(encoding="utf-8")
        must = [line for line in text.split("```")[1].strip().splitlines() if line]
        self.assertLessEqual(len(must), 6)
        said = subprocess.run([sys.executable, str(ROOT / "bin" / "hebrew")], capture_output=True, text=True, check=False).stdout
        for word in set(re.findall(r"\bhebrew (load|start|stop|status|doctor|receive|share|daily)\b", text)):
            self.assertIn(f"hebrew {word}", said)
        self.assertEqual(html.unescape(text), text)


if __name__ == "__main__":
    unittest.main()
