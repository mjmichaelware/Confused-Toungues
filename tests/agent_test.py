"""The agent: its log, its limits, its roles, and what it does when it is stopped, cut off or lied to."""

import ast
import contextlib
import dataclasses
import datetime
import json
import os
import random
import shutil
import signal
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

from src.agent import audit, chores, flow, kernel, limits, lock, log, memory, permit, tools
from src.agent import __main__ as start
from src.agent.kernel import Gap, Kernel, Stopped
from src.agent.roles import asker, librarian, measurer, reader, witness
from src.agent.task import Task
from src.claim import drawer
from src.data.store import book_path, choose, connect, mine, setting
from src.learn import met

ROOT = Path(__file__).resolve().parents[1]
HAND = ROOT / "tests" / "hand"
MONDAY = datetime.datetime(2030, 1, 7, 9, 0)
FULL = (90, False)


class Agent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = connect(readonly=True)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def setUp(self):
        room = tempfile.TemporaryDirectory()
        self.addCleanup(room.cleanup)
        self.folder = Path(room.name)
        self.mine = mine(self.folder / "mine.db")
        self.addCleanup(lambda: self.mine.close())

    def kernel(self, asked=False, now=MONDAY, battery=FULL, **given):
        return Kernel(self.db, self.mine, self.folder, asked=asked, clock=lambda: now, battery=lambda: battery, **given)

    def job(self, do=lambda: "Done.", touches=("table:setting",), works=True, kind="check", plan="Try something."):
        """A job that counts as done once it ran, if it works."""
        ran = []
        return Task("try", "", kind, plan, touches, lambda: bool(ran) and works, lambda: ran.append(1) or do())

    def rows(self, text="SELECT * FROM event ORDER BY number"):
        return [dict(r) for r in self.mine.execute(text)]


class Written(Agent):
    def test_A01_a_changed_row_is_found(self):
        for n in range(5):
            log.add(self.mine, "agent", "Plan", effect="Done", of=log.add(self.mine, "agent", f"Plan {n}"))
        self.assertIsNone(log.check(self.mine, whole=True))
        for command in ("UPDATE event SET effect = 'x' WHERE number = 4", "DELETE FROM event WHERE number = 4"):
            with self.assertRaises(sqlite3.Error):
                self.mine.execute(command)
        for number, change in ((4, "effect = 'Something else'"), (1, "time = '2020-01-01T00:00:00+00:00'"), (10, "who = 'you'")):  # the last row too
            with contextlib.closing(mine(self.folder / f"changed{number}.db")) as other:
                self.mine.backup(other)
                other.executescript(f"DROP TRIGGER event_stands; UPDATE event SET {change} WHERE number = {number};")
                self.assertEqual(log.check(other, whole=True), number, change)

    def test_A02_a_bad_chain_means_read_only(self):
        log.add(self.mine, "agent", "One")
        log.add(self.mine, "agent", "Two")
        self.mine.executescript("DROP TRIGGER event_stays; PRAGMA foreign_keys = OFF; DELETE FROM event WHERE number = 1;")
        self.assertEqual(log.check(self.mine), 1)
        for act in (lambda: log.add(self.mine, "agent", "Three"), lambda: flow.answer(self.kernel(True), "gen 1:1"), lambda: self.kernel().run(chores.due(self.kernel()))):
            with self.assertRaisesRegex(log.Broken, "Row 1 of the log is not as it was written"):
                act()
        self.assertEqual(len(self.rows()), 1)
        self.mine.executescript((ROOT / "src/data/mine.sql").read_text(encoding="utf-8"))
        kept = log.start_over(self.mine, self.folder)
        self.assertEqual([r["plan"] for r in json.loads((self.folder / kept).read_text(encoding="utf-8"))], ["Two"])
        self.assertEqual(log.add(self.mine, "agent", "New"), 1)
        self.assertIsNone(log.check(self.mine, whole=True))

    def test_A03_two_at_once_cannot_happen(self):
        hold = f"import time\nfrom pathlib import Path\nfrom src.agent.lock import only_one\nwith only_one(Path({str(self.folder)!r})):\n    print('held', flush=True); time.sleep(30)"
        first = subprocess.Popen([sys.executable, "-c", hold], cwd=ROOT, stdout=subprocess.PIPE, text=True)
        try:
            self.assertEqual(first.stdout.readline(), "held\n")
            with self.assertRaises(lock.Taken) as caught, lock.only_one(self.folder):
                self.fail("two at once")
            self.assertEqual((caught.exception.program, lock.holder(self.folder)), (first.pid, first.pid))
        finally:
            first.kill()
            first.communicate()
        self.assertIsNone(lock.holder(self.folder))  # killed, and its number is still in the file
        self.assertIn(str(first.pid), (self.folder / "agent.lock").read_text(encoding="ascii"))
        with lock.only_one(self.folder):
            pass

    def test_A04_twice_gives_the_same_result(self):
        met.see(self.mine, [f"lesson:{n}" for n in range(1, 9)], MONDAY.date())
        first = self.kernel().run(chores.due(self.kernel()))
        self.assertEqual(len(first), 4)  # everything but the line on the phone, which nobody asked for
        before = self.rows(), self.rows("SELECT * FROM met ORDER BY item"), audit.files(self.folder)
        for task in chores.due(self.kernel()):
            self.assertTrue(task.done(), task.plan)
        self.assertEqual(self.kernel().run(chores.due(self.kernel())), [])
        self.assertEqual((self.rows(), self.rows("SELECT * FROM met ORDER BY item"), audit.files(self.folder)), before)
        for make in (chores.copy, chores.ready):  # and when the same one is made to run again, the end is the same
            task = make(self.kernel(), "2030-01-07")
            task.do()
            self.assertEqual(self.rows("SELECT * FROM met ORDER BY item"), before[1])

    def test_A05_one_small_loop_owns_everything(self):
        self.assertLessEqual(len((ROOT / "src/agent/kernel.py").read_text(encoding="utf-8").splitlines()), 160)
        seen = []
        self.assertEqual(self.kernel().one(self.job(do=lambda: seen.append(self.rows()[-1]["plan"]) or "Done.")), "Done.")
        self.assertEqual(seen, ["Try something."])  # the plan was written down before the work began
        plan, effect = self.rows()
        self.assertEqual((plan["of"], effect["of"], effect["effect"]), (None, plan["number"], "Done."))

        def broken():
            raise RuntimeError("The disk is full.")
        self.assertEqual(self.kernel().one(self.job(do=broken)), "Not done. The disk is full.")
        self.assertRegex(self.kernel().one(self.job(works=False)), "^Not done. It ran to the end, but")
        for name in ("kernel", "flow", "chores", "resume", "__main__"):
            self.assertNotRegex((ROOT / f"src/agent/{name}.py").read_text(encoding="utf-8"), r"import threading|import asyncio|concurrent")

    def test_A06_the_51st_step_does_not_run(self):
        one, ran = self.kernel(), []
        with self.assertRaisesRegex(limits.Halt, "50 steps"):
            for n in range(60):
                one.step()
                ran.append(n)
        self.assertEqual(len(ran), 50)
        for given, why in (({"battery": (29, False)}, "29 percent"), ({"battery": None}, "does not say how full"), ({"now": MONDAY.replace(day=12)}, "day of rest")):
            with self.assertRaisesRegex(limits.Halt, why):
                self.kernel(**given).step()
        self.kernel(battery=(12, True)).step()  # on the charger it may
        running = self.kernel()
        running.step()
        choose(self.mine, "limits", json.dumps(limits.read({"hours": "22-6"})))  # read again at each step
        with self.assertRaisesRegex(limits.Halt, "from 22 to 6"):
            running.step()
        self.kernel(now=MONDAY.replace(hour=23)).step()
        self.kernel(now=MONDAY.replace(hour=23), asked=True).step()
        choose(self.mine, "limits", json.dumps(limits.read({"minutes": 1})))
        with mock.patch.object(limits, "spent", return_value=61), self.assertRaisesRegex(limits.Halt, "1 minutes today"):
            self.kernel().step()
        for wrong in ({"minutes": "x"}, {"steps": 0}, {"battery": 400}, {"hours": "9"}, {"hours": "9-9"}, {"hours": "9-25"}):
            with self.assertRaises(ValueError):
                limits.read(wrong)

    def test_A07_spend_send_and_delete_are_refused(self):
        for kind in (*permit.NEVER, "send", "listen", "something new", ""):
            with self.assertRaises(permit.Refused, msg=kind):
                permit.check(self.mine, kind)
            with self.assertRaises(permit.Refused, msg=kind):
                self.kernel().one(self.job(kind=kind))
        self.assertEqual(self.rows(), [])
        permit.agree(self.mine, "send", "gemini")
        permit.check(self.mine, "send", "gemini")
        with self.assertRaises(permit.Refused):  # a yes to one maker is not a yes to another
            permit.check(self.mine, "send", "groq")
        for kind in permit.NEVER:
            with self.assertRaises(ValueError):
                permit.agree(self.mine, kind)

    def test_A09_a_planted_gap_stops_the_run(self):
        def greedy():
            choose(self.mine, "anything", "1")
            (self.folder / "extra").mkdir()
            (self.folder / "extra" / "file").write_text("x", encoding="ascii")
            return "Done."
        with self.assertRaisesRegex(Gap, "file:extra"):
            self.kernel().run([self.job(do=greedy), self.job(plan="Never reached.")])
        self.assertEqual(len(self.rows()), 2)
        self.assertEqual(audit.gaps(self.mine), [(1, ["file:extra"])])
        with self.assertRaises(Gap):  # it stands still until a person has looked
            self.kernel(asked=True).one(self.job())
        choose(self.mine, kernel.HELD, "")
        with self.assertRaisesRegex(Gap, "table:met"):  # a table outside the plan is refused on the spot, and nothing is written
            self.kernel().one(self.job(do=lambda: met.see(self.mine, ["word:H1"], MONDAY.date()) or "Done."))
        self.assertEqual(self.rows("SELECT * FROM met"), [])


def _fake_phone(folder, percent=80):
    """A folder with the one command of the phone that the agent cannot do without."""
    at = folder / "termux-battery-status"
    at.write_text(f'#!/bin/sh\necho \'{{"percentage": {percent}, "plugged": "UNPLUGGED"}}\'\n', encoding="ascii")
    at.chmod(0o755)
    return str(folder)


class CutOff(Agent):
    def setUp(self):
        super().setUp()
        (self.folder / "book.db").symlink_to(book_path().resolve())
        phone = self.folder.with_name(self.folder.name + "-phone")
        phone.mkdir()
        self.addCleanup(shutil.rmtree, phone)
        self.around = os.environ | {"HEBREW_BOOK_HOME": str(self.folder), "HEBREW_BOOK_MINE": str(self.folder / "mine.db"), "PATH": f"{_fake_phone(phone)}:{os.environ['PATH']}", "PYTHONDONTWRITEBYTECODE": "1"}
        rest = (datetime.date.today().weekday() + 3) % 7
        choose(self.mine, "rest day", str(rest))

    def agent(self, *words):
        return subprocess.Popen([sys.executable, "-m", "src.agent", *words], cwd=ROOT, env=self.around, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def test_A08_ten_random_kills_lose_nothing(self):
        """The plug is pulled until ten pulls have landed in the middle of a job. Nothing is lost, and nothing is done twice."""
        today, chance = datetime.date.today(), random.Random()
        met.see(self.mine, [f"lesson:{n}" for n in range(1, 9)], today)
        written = [f"note {n}" for n in range(30000)]  # years of notes, so that a copy takes long enough to be cut off
        self.mine.executemany("INSERT INTO note (time, verse, text) VALUES ('2030-01-07', 'Gen.1.1', ?)", [(line,) for line in written])
        self.mine.commit()
        mid = pulls = 0
        while mid < 10:
            pulls += 1
            self.assertLess(pulls, 200)
            before = len(self.rows())
            doing = self.agent("once")
            while doing.poll() is None and len(self.rows()) == before:  # until it has begun
                time.sleep(.001)
            time.sleep(chance.uniform(0, .03))
            doing.send_signal(signal.SIGKILL)
            doing.communicate()
            mid += bool(log.unfinished(self.mine))
            self.assertIsNone(log.check(self.mine, whole=True))
            if mid < 10:  # with no copy there is always work to be cut off
                (self.folder / "copies" / f"{today}.db").unlink(missing_ok=True)
        said, _ = self.agent("once").communicate(timeout=60)
        self.assertIn("Nothing else is due.", said)
        self.assertEqual(log.unfinished(self.mine), [])
        self.assertEqual([r["n"] for r in self.rows("SELECT count(*) AS n FROM event WHERE of IS NOT NULL GROUP BY of HAVING n > 1")], [])
        self.assertEqual(audit.gaps(self.mine), [])
        for name in ("ready", "numbers", "drafts"):  # each of these was done once, however often it was begun
            done = [r for r in self.rows("SELECT p.task, e.effect FROM event p JOIN event e ON e.of = p.number") if json.loads(r["task"])[0] == name and not r["effect"].startswith("It was finished")]
            self.assertLessEqual(len(done), 1, name)
        self.assertEqual([r[0] for r in self.mine.execute("SELECT text FROM note ORDER BY number")], written)
        copies = list((self.folder / "copies").iterdir())
        self.assertEqual([c.name for c in copies], [f"{today}.db"])
        with contextlib.closing(sqlite3.connect(copies[0])) as copy:
            self.assertEqual([r[0] for r in copy.execute("SELECT text FROM note ORDER BY number")], written)

    def test_A08_a_question_that_was_cut_off_is_kept(self):
        ask = "from src.agent.kernel import Kernel; from src.agent import flow; from src.data.store import *; import signal, os\nflow.librarian.gather = lambda *_: os.kill(os.getpid(), signal.SIGKILL)\n" \
              "from src.data.fetch import home\nflow.answer(Kernel(connect(readonly=True), mine(), home(), asked=True), 'eve ate an apple')"
        self.assertEqual(subprocess.run([sys.executable, "-c", ask], cwd=ROOT, env=self.around, check=False).returncode, -signal.SIGKILL)
        self.assertEqual([a["text"] for a in memory.every(self.mine)], ["eve ate an apple"])
        self.assertEqual(len(log.unfinished(self.mine)), 1)
        with mock.patch.object(start.resume, "LIVE", 0):
            time.sleep(.01)
            start.resume.again(self.kernel(), chores.MAKERS)
        self.assertEqual(log.unfinished(self.mine), [])
        self.assertIn("What you asked is kept", self.rows()[-1]["effect"])

    def test_A26_stop_takes_under_a_second(self):
        for task in (lambda k: k.wait([sys.executable, "-c", "import time; time.sleep(30)"], 30), lambda k: [k.step() or time.sleep(.05) for _ in range(400)]):
            one = self.kernel(asked=True)
            threading.Timer(.3, kernel.stop, [self.folder]).start()
            choose(self.mine, "limits", json.dumps(limits.read({"steps": 500})))
            began = time.monotonic()
            with self.assertRaises(Stopped):
                one.one(self.job(do=lambda task=task, one=one: task(one)))
            self.assertLess(time.monotonic() - began, 1.3)
        waiting = self.agent()
        kernel.go(self.folder)
        self.assertEqual(waiting.stdout.readline(), "The agent is waiting.\n")
        kernel.stop(self.folder)
        began = time.monotonic()
        waiting.terminate()
        waiting.communicate()
        self.assertLess(time.monotonic() - began, 1)
        self.assertIn(start.STOPPED, self.agent("once").communicate()[0])  # and it stays stopped today
        kernel.go(self.folder)
        self.assertIn("Copy your part", self.agent("once").communicate()[0])

    def test_A32_refuses_and_says_why(self):
        log.add(self.mine, "agent", "One")
        self.mine.executescript("DROP TRIGGER event_stands; UPDATE event SET plan = 'Two';")
        for words in ((), ("once",)):
            doing = self.agent(*words)
            said, _ = doing.communicate(timeout=30)
            self.assertEqual((doing.returncode, said), (1, "Row 1 of the log is not as it was written. The agent only reads until you have looked at it.\n"))

    def test_A23_ready_by_morning_or_a_line_saying_why(self):
        met.see(self.mine, [f"lesson:{n}" for n in range(1, 9)], MONDAY.date())
        start.look(self.mine, self.folder, lambda: MONDAY.replace(hour=21))
        self.assertEqual(setting(self.mine, start.WAITS), limits.DARK)
        with mock.patch.dict(os.environ, self.around):
            choose(self.mine, "rest day", "5")
            start.look(self.mine, self.folder, lambda: MONDAY.replace(hour=21))
        held = chores.held(self.mine)
        self.assertEqual((held["day"], setting(self.mine, start.WAITS)), ("2030-01-08", ""))
        self.assertTrue(held["pairs"] and held["verse"])
        (Path(self.around["PATH"].split(":")[0]) / "termux-battery-status").write_text('#!/bin/sh\necho \'{"percentage": 7, "plugged": "UNPLUGGED"}\'\n', encoding="ascii")
        with mock.patch.dict(os.environ, self.around):
            start.look(self.mine, self.folder, lambda: MONDAY.replace(day=8, hour=21))
        self.assertEqual(setting(self.mine, start.WAITS), "The battery is at 7 percent and not charging.")


class Chores(Agent):
    def test_A24_a_changed_count_is_named(self):
        self.assertEqual(chores.changed_numbers(self.db), [])
        book = json.loads((ROOT / "book/measured.json").read_text(encoding="utf-8"))
        book["probes"]["H6763"]["count"] = 40
        book["size"]["verses"] += 1
        (self.folder / "measured.json").write_text(json.dumps(book), encoding="utf-8")
        drawer.put(self.mine, {"claim": "Moses had horns"})
        with mock.patch.object(chores, "BOOK", self.folder):
            effects = dict(self.kernel().run(chores.due(self.kernel())))
        self.assertEqual(effects["Check the numbers against the book."], "Changed: Hebrew verses: the book says 23,214, the database holds 23,213; uses of H6763: the book says 40, the database holds 41.")
        self.assertEqual(effects["List the answers that wait for you."], "1 waits for your yes: Moses had horns.")
        self.assertEqual(drawer.every(self.mine)[0]["state"], "proposed")  # it only reports

    def test_A25_on_the_day_of_rest_nothing_but_your_own_asks(self):
        saturday = MONDAY.replace(day=12)
        with self.assertRaisesRegex(limits.Halt, "day of rest"):
            self.kernel(now=saturday).run(chores.due(self.kernel(now=saturday)))
        flow.answer(self.kernel(asked=True, now=saturday), "gen 2:21")
        self.assertEqual([r["who"] for r in self.rows("SELECT who FROM event WHERE of IS NULL")], ["you"])


class Roles(Agent):
    def packet(self, text):
        read = reader.read(self.db, text)
        return measurer.measure(self.db, self.mine, librarian.gather(self.db, self.mine, read), read["verses"] if read["named"] and len(read["verses"]) == 2 else ())

    def test_A10_wrong_shape_is_refused_before_running(self):
        ran = []
        spy = {name: dataclasses.replace(tool, run=lambda *_, **__: ran.append(1)) for name, tool in tools.TOOLS.items()}
        with mock.patch.object(tools, "TOOLS", spy):
            for name, given in (("verse", {"ref": "Gen 1:1"}), ("verse", {"ref": "Gen.1.1'; DROP TABLE word"}), ("verse", {}), ("verse", {"ref": "Gen.1.1", "more": 1}), ("word", {"code": "6763"}), ("word", {"code": 6763}), ("claim", {"number": "20"}),
                                ("claim", {"number": True}), ("find_word", {"text": ""}), ("find_word", {"text": "x" * 301}), ("gather", {"text": "x", "verses": ["Gen.1.1"] * 6, "words": [], "how": "x"}), ("nothing", {})):
                with self.assertRaises(tools.WrongShape, msg=(name, given)):
                    tools.call(self.mine, self.db, name, **given)
        self.assertEqual(ran, [])
        with mock.patch.object(tools, "TOOLS", {"verse": dataclasses.replace(tools.TOOLS["verse"], run=lambda *_, **__: {"id": "x"})}), self.assertRaises(tools.WrongShape):
            tools.call(self.mine, self.db, "verse", ref="Gen.1.1")
        with mock.patch.object(tools, "TOOLS", {"verse": dataclasses.replace(tools.TOOLS["verse"], leave="delete")}), self.assertRaises(permit.Refused):
            tools.call(self.mine, self.db, "verse", ref="Gen.1.1")
        self.assertEqual(tools.call(self.mine, self.db, "word", code="H6763")["count"], 41)

    def test_A11_fifty_messy_questions(self):
        found, missed = 0, []
        for text, kind, want in json.loads((HAND / "messy.json").read_text(encoding="utf-8"))["questions"]:
            read = reader.read(self.db, text)
            first = {"claim": [c["claim"] for c in read["claims"][:1]], "verse": read["verses"][:1], "word": [f"{w['language']}{w['number']}" for w in read["words"][:1]]}.get(kind, [read["kind"]])
            good = want in first if kind in ("claim", "verse", "word") else read["kind"] == kind
            found += good
            missed += [] if good else [text]
        self.assertGreaterEqual(found, 45, missed)
        unsure = reader.read(self.db, "ezekiel wheels ufo")
        self.assertEqual((unsure["kind"], unsure["question"].count("?")), ("unsure", 1))  # one short question, and no guess

    def test_A12_the_librarian_has_no_network(self):
        with mock.patch.object(socket, "socket", side_effect=AssertionError("a network call")), mock.patch.object(socket, "create_connection", side_effect=AssertionError("a network call")):
            for text in ("does the bible say eve ate an apple", "gen 3:16", "what does hesed mean", "jesus wept"):
                packet = self.packet(text)
                self.assertTrue(packet["verses"])
                self.assertLessEqual(len(packet["words"]), 5)
                self.assertLessEqual(len(packet["links"]), 3)
        self.assertIsNone(librarian.gather(self.db, self.mine, reader.read(self.db, "asdf qwer zxcv")))
        for name in ("roles/librarian", "roles/measurer", "roles/reader", "tools"):
            names = {a.name for node in ast.walk(ast.parse((ROOT / f"src/agent/{name}.py").read_text(encoding="utf-8"))) if isinstance(node, ast.Import) for a in node.names}
            self.assertFalse(names & {"urllib.request", "socket", "http.client", "subprocess"}, name)

    def test_A13_each_number_has_its_twin(self):
        for text in ("gen 3:16 and gen 4:7", "gen 1:1 and 3 john 1:4", "gen 1:2", "ps 23:4", "mark 1:4", "the serpent was satan"):
            packet = self.packet(text)
            self.assertEqual(measurer.bare(packet), [], text)
            for part in (*packet["links"], *filter(None, [packet.get("bridge")])):
                self.assertRegex(part["odds"], r"luck|Luck|No bridge", part["id"])
        self.assertEqual(measurer.bare({"links": [{"id": "x", "bits": 30}], "bridge": None}), ["x"])
        self.assertIn("No bridge", self.packet("gen 1:1 and 3 john 1:4")["bridge"]["odds"])

    def test_A20_a_hundred_planted_errors(self):
        caught = good = planted = true = 0
        slipped = []
        for row in json.loads((HAND / "witness.json").read_text(encoding="utf-8"))["packets"]:
            packet = self.packet(row["ask"])
            for text, ids in row["true"]:
                true += 1
                good += not witness.problem(packet, {"text": text, "ids": ids})
            for text, ids, _ in row["false"]:
                planted += 1
                why = witness.problem(packet, {"text": text, "ids": ids})
                self.assertNotIn("names a fact", why, text)  # each planted error stands on a real id
                caught += bool(why)
                slipped += [] if why else [text]
        self.assertEqual(planted, 100)
        self.assertGreaterEqual(caught, 98, slipped)
        self.assertGreaterEqual(good / true, .9)  # a Witness that refused everything would catch them all too

    def test_A22_one_question_at_a_time(self):
        self.assertIsNone(asker.ask(self.db, self.mine, MONDAY.date()))
        met.see(self.mine, [f"lesson:{n}" for n in range(1, 9)], MONDAY.date())
        first = asker.ask(self.db, self.mine, MONDAY.date())
        key = first["turn"]["key"]
        self.assertEqual(asker.ask(self.db, self.mine, MONDAY.date())["turn"]["key"], key)  # the same one until it is answered
        self.assertNotIn("mark", first["turn"])
        other = self.db.execute("SELECT key FROM contrast WHERE key != ? LIMIT 1", (key,)).fetchone()["key"]
        for act in (lambda: asker.show(self.db, self.mine, other), lambda: asker.close(self.kernel(True), other, "", True, MONDAY.date())):
            with self.assertRaisesRegex(ValueError, "Another question is open"):
                act()
        shown = asker.show(self.db, self.mine, key)
        self.assertTrue(shown["say"].startswith(shown["mark"]))
        asker.close(self.kernel(True), key, "the last letter", True, MONDAY.date())
        self.assertEqual(self.rows("SELECT words, chose FROM turn"), [{"words": "the last letter", "chose": "clear"}])
        self.assertRegex(self.rows()[-1]["effect"], "^It comes back on ")
        self.assertNotEqual(asker.ask(self.db, self.mine, MONDAY.date())["turn"]["key"], key)

if __name__ == "__main__":
    unittest.main()
