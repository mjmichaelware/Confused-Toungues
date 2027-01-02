"""Lessons, pairs, memory and reading drills."""

import contextlib
import datetime
import os
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

from src.agent import log
from src.claim import tone
from src.data.clean import letters as only
from src.data.store import MINE_NUMBER, connect, mine
from src.learn import answer_drill, bare, contrast, help, lessons, letters, met, notes, phrase, pick, plan, ready, self_test, sound_out, speech_in, spot, store, turn
from src.serve.device import speech, voice

DAY = datetime.date(2030, 1, 7)  # a Monday


def later(days):
    return DAY + datetime.timedelta(days=days)


class Learning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = connect(readonly=True)
        cls.every = [store.get(cls.db, n) for n in range(1, 56)]

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def setUp(self):
        room = tempfile.TemporaryDirectory()
        self.addCleanup(room.cleanup)
        self.file = Path(room.name) / "mine.db"
        self.mine = mine(self.file)
        self.addCleanup(self.mine.close)

    def do(self, *numbers, day=DAY):
        """Lessons done on a day."""
        for n in numbers:
            met.see(self.mine, [f"lesson:{n}", *(f"word:H{x}" for x in self.every[n - 1]["words"])], day)


class Lessons(Learning):
    def test_T01_every_lesson_has_what_a_lesson_needs(self):
        self.assertEqual([x["number"] for x in self.every], list(range(1, 56)))
        for x in self.every:
            heads = [head for head, _ in x["lines"]]
            self.assertIn("CONTRAST", heads, x["number"])
            self.assertEqual(heads[-1], "DONE WHEN", x["number"])
            self.assertNotRegex(str(x["lines"]), r"[{}]", x["number"])
            for head, pieces in x["lines"]:
                if pieces[0][0] != "table":
                    last = pieces[-1]
                    self.assertTrue(last[-1] in ".?!:" if isinstance(last, str) else last[0] == "verse", (x["number"], head, last))

    def test_T02_no_made_up_hebrew(self):
        found = set()
        for (text,) in self.db.execute("SELECT text FROM word"):
            found.add(only(text))
        for x in self.every:
            self.assertEqual(lessons.unwritten(next(y for y in lessons.lessons() if y["number"] == x["number"])), [], x["number"])
            for _, pieces in x["lines"]:
                for p in pieces:
                    if p[0] == "form":
                        self.assertTrue(only(p[1]) in found or any(only(p[1]) in w for w in found), p)
        broken = dict(lessons.lessons()[0], lines=[("RULE", "{f:מַלֵּךְךָ} is not a word.")])
        self.assertTrue(lessons.unwritten(broken))

    def test_T03_needs_point_back(self):
        every = lessons.lessons()
        place = {n: i for i, n in enumerate(lessons.order(every))}
        for x in every:
            self.assertTrue(all(place[m] < place[x["number"]] for m in x["needs"]), x["number"])
        circle = [dict(every[0], number=1, needs=[2]), dict(every[1], number=2, needs=[1])]
        with self.assertRaises(lessons.BadLesson):
            lessons.order(circle)

    def test_T04_letter_drill_uses_real_words(self):
        written = {r["bare"] for r in self.db.execute("SELECT DISTINCT bare FROM word")}
        for pair in letters.PAIRS:
            rows = letters.drill(self.db, pair)
            self.assertGreaterEqual(len(rows), 5, pair)
            for row in rows:
                a, b = (w["letters"] for w in row["words"])
                self.assertTrue({a, b} <= written, (a, b))
                self.assertEqual([a[row["at"]], b[row["at"]]], list(pair))
                self.assertEqual(a[:row["at"]] + a[row["at"] + 1:], b[:row["at"]] + b[row["at"] + 1:])
                self.assertEqual([only(w["word"]) for w in row["words"]], [a, b])

    def test_T20_every_verse_can_go_bare(self):
        for ref in ("Gen.1.1", "Ps.119.1", "Dan.2.4", "Gen.8.17"):
            rows = bare.words(self.db, ref)
            self.assertTrue(rows)
            for plain, full, sound, _ in rows:
                self.assertRegex(plain, "^[א-ת]+$")
                self.assertEqual(plain, only(full))
                self.assertTrue(sound)
        self.assertFalse(bare.offered({1, 2, 10}))
        self.assertTrue(bare.offered({11}))


class Pairs(Learning):
    def test_T06_pairs_enough_and_every_form_written(self):
        rows = self.db.execute("SELECT * FROM contrast ORDER BY place").fetchall()
        self.assertGreaterEqual(len(rows), 600)
        for r in rows:
            self.assertNotEqual(r["form_a"], r["form_b"])
            self.assertTrue(r["mark"])
            self.assertTrue(1 <= r["lesson"] <= 55)
            for side in "ab":
                row = self.db.execute("SELECT text, lemma FROM word WHERE verse = ? AND position = ?", (r[f"verse_{side}"], r[f"at_{side}"])).fetchone()
                self.assertIsNotNone(row, r["key"])
                self.assertIn(only(r[f"form_{side}"]), only(row["text"]), r["key"])

    def test_T07_the_printed_pairs_come_first(self):
        hand = contrast.by_hand()
        self.assertEqual(len(hand), 104)
        first = self.db.execute("SELECT form_a, form_b, mark FROM contrast ORDER BY place LIMIT ?", (len(hand),)).fetchall()
        kept = {(r["form_a"], r["form_b"]) for r in first}
        for _, one, two, *_ in hand:
            self.assertIn((one, two), kept)

    def test_T08_only_what_was_taught_and_no_kind_twice(self):
        self.assertEqual(pick.sitting(self.db, self.mine, DAY), [])
        self.do(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 17, 18)
        for day in range(0, 12):
            rows = pick.sitting(self.db, self.mine, later(day))
            self.assertLessEqual(len(rows), pick.SIZE)
            self.assertTrue(rows)
            kinds = [r["kind"] for r, _ in rows]
            self.assertTrue(all(a != b for a, b in zip(kinds, kinds[1:])), kinds)
            self.assertTrue({r["lesson"] for r, _ in rows} <= met.lessons(self.mine))
            self.assertLessEqual(sum("pair:" + r["key"] not in {m["item"] for m in self.mine.execute("SELECT item FROM met")} for r, _ in rows), pick.NEW)
            for r, way in rows:
                turn.choose(self.db, self.mine, r["key"], "", day % 3 != 0, later(day), way)

    def test_T09_it_keeps_what_was_met_and_nothing_about_you(self):
        names = {r["name"] for t in self.mine.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall() for r in self.mine.execute(f"PRAGMA table_info({t['name']})")}
        self.assertFalse(names & {"score", "grade", "level", "rank", "streak", "points", "right", "wrong", "correct", "mastery", "skill"}, names)
        met.see(self.mine, ["word:H430"], DAY)
        met.see(self.mine, ["word:H430"], later(3))
        row = self.mine.execute("SELECT * FROM met").fetchone()
        self.assertEqual((row["first_time"], row["last_time"], row["times_seen"], row["next_time"]), ("2030-01-07", "2030-01-10", 2, None))

    def test_T10_gaps_and_a_week_away(self):
        day, gaps = DAY, []
        for _ in range(7):
            then = met.set_aside(self.mine, "pair:x", True, day)
            gaps.append((then - day).days)
            day = then
        self.assertEqual(gaps, [1, 3, 7, 16, 35, 90, 90])
        self.assertEqual(met.set_aside(self.mine, "pair:x", False, day), day + datetime.timedelta(days=1))
        for n in range(100):
            met.set_aside(self.mine, f"claim:{n}", True, DAY)
        seen, day = [], later(8)
        for ahead in range(5):
            rows = met.waiting(self.mine, "claim", later(8 + ahead))
            self.assertLessEqual(len(rows), met.WAITING)
            seen += rows
            for item in rows:
                met.set_aside(self.mine, item, True, later(8 + ahead))
        self.assertEqual(len({*seen}), 100)

    def test_T11_your_words_come_first_and_are_kept_as_they_are(self):
        self.do(4)
        row = self.db.execute("SELECT * FROM contrast WHERE lesson = 4 ORDER BY place LIMIT 1").fetchone()
        shown = turn.show(row)
        self.assertNotIn(row["mark"], str(shown))
        after = turn.mark(self.db, self.mine, row["key"])
        self.assertEqual((after["mark"], after["before"]), (row["mark"], None))
        for pole in after["poles"]:
            self.assertIn(only(pole["form"]), only(pole["verse"]["words"][pole["at"] - 1][0]))
        then = turn.choose(self.db, self.mine, row["key"], "  zebra, not an answer ", True, DAY)
        self.assertEqual(then, later(1))  # the person said clear, and nothing looked at the words
        self.assertEqual(turn.mark(self.db, self.mine, row["key"])["before"][0], "zebra, not an answer")
        with self.assertRaises(ValueError):
            turn.choose(self.db, self.mine, "no such pair", "", True, DAY)

    def test_T26_the_test_is_of_the_method(self):
        self.assertIsNone(self_test.report(self.mine, later(40)))
        self_test.start(self.mine, DAY)
        keys = [r["key"] for r in self.db.execute("SELECT key FROM contrast ORDER BY place LIMIT 200")]
        ways = {k: self_test.way(self.mine, k) for k in keys}
        self.assertTrue(70 < sum(w == "apart" for w in ways.values()) < 130)
        for number, key in enumerate(keys[:60]):
            for again, clear in enumerate((True, ways[key] == "mixed" or number % 3 == 0)):
                self.mine.execute("INSERT INTO turn (time, item, words, chose, way) VALUES (?, ?, '', ?, ?)", (f"2030-01-{8 + again:02} 10:00:00", "pair:" + key, "clear" if clear else "again", ways[key]))
        self.assertIsNone(self_test.report(self.mine, later(29)))
        told = self_test.report(self.mine, later(30))
        self.assertEqual(told["mixed"][0], told["mixed"][1])
        self.assertLess(told["luck"], .01)
        self.assertIn("two ways of practicing", told["line"])
        self.assertNotRegex(told["line"], r"(?i)\byour? (level|score|grade|memory)")
        self.assertAlmostEqual(self_test.luck(5, 10, 5, 10), 1)
        self.assertAlmostEqual(self_test.luck(3, 3, 0, 3), .1)


class Reading(Learning):
    def test_T12_only_you_move_the_switches(self):
        self.assertEqual(help.get(self.mine), {"letters": True, "glosses": True, "vowels": True})
        self.assertIsNone(help.offer(self.mine))
        self.do(11)
        self.assertEqual(help.offer(self.mine)["switch"], "letters")
        self.assertTrue(help.get(self.mine)["letters"])  # offered, and still on
        help.asked(self.mine, "letters")
        self.assertIsNone(help.offer(self.mine))
        for on in (False, True, False):
            self.assertEqual(help.put(self.mine, "glosses", on)["glosses"], on)
        with self.assertRaises(ValueError):
            help.put(self.mine, "everything", False)

    def test_T13_one_new_word_at_most(self):
        self.do(*range(1, 11))
        known = met.words(self.mine)
        offered = ready.verses(self.db, self.mine, 20)
        self.assertEqual(len(offered), 20)
        for row in offered:
            lemmas = self.db.execute("SELECT DISTINCT l.number, l.rank, l.name FROM use u JOIN lemma l ON l.language = 'H' AND l.number = u.lemma WHERE u.language = 'H' AND u.verse = ?", (row["verse"],)).fetchall()
            new = {r["number"] for r in lemmas if r["rank"] and r["number"] not in known}
            self.assertLessEqual(len(new), 1, row["verse"])
            self.assertEqual({w["number"] for w in row["new"]}, new)
            self.assertEqual({w["number"] for w in row["names"]}, {r["number"] for r in lemmas if r["name"]})
            self.assertTrue(all(w["sound"] for w in row["names"]))
        met.see(self.mine, ["verse:" + offered[0]["verse"]], DAY)
        self.assertNotIn(offered[0]["verse"], [r["verse"] for r in ready.verses(self.db, self.mine, 20)])

    def test_T14_the_sentence_is_about_the_chapter(self):
        empty = ready.share(self.db, self.mine, "Gen", "1")
        self.assertEqual(empty["met"], 0)
        met.see(self.mine, [f"word:H{r['number']}" for r in self.db.execute("SELECT number FROM lemma WHERE language = 'H'")], DAY)
        full = ready.share(self.db, self.mine, "Gen", "1")
        self.assertEqual(full["met"], full["words"])
        self.assertTrue(full["line"].startswith("Genesis 1 has"))
        self.assertNotRegex(full["line"], r"(?i)\b(your|level|progress|score)\b")

    def test_T15_halves_then_quarters(self):
        self.assertEqual(phrase.lines(self.db, "Gen.1.1"), [[1, 2, 3], [4, 5, 6, 7]])
        for ref in ("Gen.1.2", "Ps.1.1", "Job.3.3", "Prov.1.7", "Isa.40.3", "Dan.7.13"):
            count = self.db.execute("SELECT count(*) FROM word WHERE verse = ?", (ref,)).fetchone()[0]
            halves, quarters = phrase.lines(self.db, ref), phrase.lines(self.db, ref, 2)
            for lines in (halves, quarters):
                self.assertEqual([w for line in lines for w in line], list(range(1, count + 1)), ref)
            self.assertEqual(len(halves), 2, ref)
            self.assertTrue(2 <= len(quarters) <= 4, ref)
            self.assertIn(halves[0][-1], [q[-1] for q in quarters], ref)

    def test_T16_verbs_and_halves_without_one(self):
        first, second = spot.verbs(self.db, "Ps.23.1")
        self.assertEqual((first["verbs"], second["verbs"]), ([], [6]))
        self.assertIn("no verb", first["line"])
        for ref, n in (("Gen.1.1", 2), ("Gen.4.1", 2), ("Ruth.1.16", 1)):
            self.assertIn(n, spot.verbs(self.db, ref)[0]["verbs"])
        none = next(r["id"] for r in self.db.execute("SELECT id FROM verse v WHERE plane = 'hebrew' AND NOT EXISTS (SELECT 1 FROM word w WHERE w.verse = v.id AND w.grammar LIKE '%V%') ORDER BY place"))
        self.assertIn("There is no verb at all", spot.verbs(self.db, none)[0]["line"])

    def test_T17_what_was_moved_to_the_front(self):
        self.assertEqual(spot.front(self.db, "Gen.4.1")["front"], [1])  # the man knew
        self.assertEqual(spot.front(self.db, "Gen.4.4")["front"], [1])  # and Abel, he too
        story = spot.front(self.db, "Gen.1.3")
        self.assertEqual((story["front"], "story form" in story["line"]), ([], True))
        for r in self.db.execute("SELECT verse, position FROM word JOIN verse ON verse.id = verse WHERE grammar LIKE 'HC/V_w%' AND position = 1 LIMIT 300"):
            self.assertEqual(spot.front(self.db, r["verse"])["front"], [])

    def test_T18_it_works_with_no_voice(self):
        self.assertFalse(voice.ready())
        quiet = sound_out.verse(self.db, "Gen.1.1")
        self.assertFalse(quiet["spoke"])
        self.assertTrue(quiet["sound"].startswith("bereshit bara elohim"))
        said = []
        loud = sound_out.word("שָׁלוֹם", "shalom", speak=lambda text: said.append(text) or True)
        self.assertTrue(loud["spoke"] and said)
        self.assertIn("modern Israeli", loud["line"])

    def test_T19_it_says_what_it_heard(self):
        line = "בראשית ברא אלוהים את השמיים ואת הארץ"
        self.assertEqual(speech_in.verse(self.db, "Gen.1.1", line)["found"], [1, 2, 3, 4, 5, 6, 7])
        part = speech_in.verse(self.db, "Gen.1.1", "בראשית ברא")
        self.assertEqual(part["found"], [1, 2])
        for heard in (line, "בראשית ברא", "banana", ""):
            self.assertNotRegex(speech_in.verse(self.db, "Gen.1.1", heard)["line"], r"(?i)wrong|incorrect|mistake|error")
        rows = self.db.execute("SELECT text, sound FROM word WHERE bare = 'שבת' LIMIT 1").fetchall()
        for said in ("שבת", "סבט", "shabbat", "shabat"):  # old and modern, and how the letters are typed
            self.assertEqual(speech_in.compare(rows, said)["found"] if re.search("[א-ת]", said) or "a" in rows[0]["sound"] else [1], [1], said)

    def test_P07_the_voice_never_hangs(self):
        with tempfile.TemporaryDirectory() as room:
            slow = Path(room) / voice.COMMAND
            slow.write_text("#!/bin/sh\nsleep 30\n")
            slow.chmod(0o755)
            before, limit = os.environ["PATH"], voice.LONGEST
            os.environ["PATH"], voice.LONGEST = f"{room}:{before}", .3
            try:
                self.assertTrue(voice.ready())
                self.assertIs(voice.speak("שלום"), False)
                slow.write_text("#!/bin/sh\nexit 0\n")
                self.assertIs(voice.speak("שלום"), True)
            finally:
                os.environ["PATH"], voice.LONGEST = before, limit
        self.assertIs(voice.speak("שלום"), False)

    def test_P08_listening_is_off_until_you_turn_it_on(self):
        with tempfile.TemporaryDirectory() as room:
            tool, trace = Path(room) / speech.COMMAND, Path(room) / "was-run"
            tool.write_text(f"#!/bin/sh\ntouch {trace}\necho shalom\n")
            tool.chmod(0o755)
            before = os.environ["PATH"]
            os.environ["PATH"] = f"{room}:{before}"
            try:
                self.assertEqual(speech.listen(self.mine), "")
                self.assertFalse(trace.exists())
                speech.allow(self.mine, True)
                self.assertEqual(speech.listen(self.mine), "shalom")
                speech.allow(self.mine, False)
                self.assertEqual(speech.listen(self.mine), "")
            finally:
                os.environ["PATH"] = before
        self.assertIn("sending the sound to the company", speech.SAYS)


class Plans(Learning):
    def test_T21_claims_as_someone_would_say_them(self):
        told, seen = [], set()
        for week in range(4):
            for day in range(6):
                for n in answer_drill.next_claims(self.db, self.mine, later(7 * week + day), plan.CLAIMS[day]):
                    told.append(n)
                    seen.add(n)
                    met.set_aside(self.mine, f"claim:{n}", True, later(7 * week + day))
            self.assertEqual(len(told), 10 * (week + 1))
        sections = {r["section"] for r in self.db.execute(f"SELECT DISTINCT section FROM claim WHERE number IN ({','.join(map(str, seen))})")}
        self.assertGreater(len(sections), 5)
        for n in seen:
            card = answer_drill.hear(self.db, n)
            self.assertTrue(card["heard"])
            self.assertNotRegex(" ".join(card["then"]), r"(?i)win|beat|score|right|wrong")

    def test_T22_both_sides_in_their_own_words(self):
        every = {r["claim"]: r["argued"] for r in self.db.execute("SELECT claim, argued FROM claim")}
        for claim, both in answer_drill.sides().items():
            self.assertTrue(every.get(claim), claim)  # only where the book says that people differ
            self.assertEqual(len(both), 2)
            self.assertNotEqual(*both)
            for side in both:
                self.assertFalse(tone.sneers(side), side)
                self.assertNotRegex(side, r"(?i)\b(foolish|silly|absurd idea|naive|so-called|merely|claims? that|heres)", side)
        contested = [c for c, text in every.items() if text]
        self.assertEqual(sorted(set(contested) - set(answer_drill.sides())), ["Babel was punished for building too high"])
        self.assertIsNone(answer_drill.two(self.db, 20))

    def test_T23_a_missed_day_just_moves(self):
        week = plan.week(self.db, self.mine, DAY)
        self.assertEqual([d["date"] for d in week if d["rest"]], ["2030-01-12"])  # Saturday
        self.assertEqual([d["lesson"]["number"] for d in week if not d["rest"]], [1, 2, 3, 4, 5, 6])
        self.do(1)
        self.assertEqual(plan.week(self.db, self.mine, later(1))[0]["lesson"]["number"], 2)
        away = plan.week(self.db, self.mine, later(16))  # two weeks later, nothing was piled up and nothing is said about it
        self.assertEqual(away[0]["lesson"]["number"], 2)
        self.assertEqual({k for d in away for k in d}, {"date", "day", "rest", "lesson", "pairs", "reading", "claims"})
        plan.choose_rest_day(self.mine, 6)
        self.assertEqual([d["day"] for d in plan.week(self.db, self.mine, DAY) if d["rest"]], ["Sunday"])
        self.assertEqual(plan.today(self.db, self.mine, later(6))["line"], "A day of rest. Nothing is waiting.")
        self.do(*range(2, 12))
        busy = plan.today(self.db, self.mine, later(1))
        self.assertTrue(busy["lesson"] and busy["pairs"] and busy["verses"] and busy["chapter"] and len(busy["claims"]) == 2)

    def test_T24_the_printed_order_and_free_to_skip(self):
        printed = {int(n): name for name, n in re.findall(r"(?ms)^#### ([^\n]+)\n(?:(?!^####).)*?^READING ORDER: (\d+) of 929", Path("docs/Hebrew_Book_of_Knowledge.txt").read_text(encoding="utf-8"))}
        rows = self.db.execute("SELECT * FROM path ORDER BY place").fetchall()
        self.assertEqual(len(rows), 929)
        self.assertEqual({r["place"]: plan.title(f"{r['book']}.{r['chapter']}") for r in rows}, printed)
        order = plan.path(self.db)
        self.assertEqual((len(order), len(set(order)), order[0], order[1]), (929, 929, "Gen.22", "Ruth.1"))
        self.assertTrue(all(c.split(".")[0] in plan.LAST for c in order[-56:]))
        self.assertEqual(plan.next_chapter(self.db, self.mine)["chapter"], "Gen.22")
        plan.skip(self.mine, "Gen.22", DAY)
        self.assertEqual(plan.next_chapter(self.db, self.mine)["chapter"], "Ruth.1")

    def test_T25_notes_are_yours_and_kept_apart(self):
        number = notes.put(self.mine, "Gen.1.1", "  Two halves, one sky. ")
        notes.put(self.mine, "Gen.1.2", "Dark water.")
        self.assertEqual([(n["text"], n["whose"]) for n in notes.of(self.mine, "Gen.1.1")], [("Two halves, one sky.", "yours")])
        self.assertEqual(len(notes.every(self.mine)), 2)
        with self.assertRaises(sqlite3.OperationalError):
            self.db.execute("SELECT * FROM note")  # the book itself has no place for them
        self.assertEqual(notes.take_out(self.mine, number), 1)
        with self.assertRaises(ValueError):
            notes.put(self.mine, "Gen.1.1", "   ")

    def test_S024_the_persons_file_is_brought_along(self):
        old = self.file.with_name("old.db")
        with contextlib.closing(sqlite3.connect(old)) as db:
            db.executescript("CREATE TABLE schema_meta (id INTEGER PRIMARY KEY CHECK (id = 1), number INTEGER NOT NULL); INSERT INTO schema_meta VALUES (1, 1);"
                             "CREATE TABLE met (item TEXT PRIMARY KEY, first_time TEXT, last_time TEXT, times_seen INTEGER NOT NULL DEFAULT 0, next_time TEXT); INSERT INTO met VALUES ('word:H1', '2029-01-01', '2029-01-01', 3, NULL);")
        with contextlib.closing(mine(old)) as db:
            self.assertEqual(db.execute("SELECT number FROM schema_meta").fetchone()["number"], MINE_NUMBER)
            self.assertEqual(tuple(db.execute("SELECT times_seen, gap FROM met").fetchone()), (3, 0))
            notes.put(db, "Gen.1.1", "still here")
            log.add(db, "agent", "A plan")


if __name__ == "__main__":
    unittest.main()
