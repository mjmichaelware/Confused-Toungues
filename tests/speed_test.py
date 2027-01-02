"""Atom Q-12: a slow answer is no answer. Every kind of page and record is timed, the heaviest ones too.

python3 -m tests.speed_test prints the times. Run it on the phone: a fast machine proves little, so the test here asks for a third of the time a phone is given.
"""

import os
import sys
import time
import unittest

from tests.alone import Alone

PHONE = "com.termux" in os.environ.get("PREFIX", "")
MOST, SHARE = .3 if PHONE else .1, .95  # seconds, and how many of a hundred have to keep to it
WORDS = ("H6763", "H8669", "H853", "H3068", "H5921", "H430", "H559", "H2617", "H7307", "G2532", "G3588", "G26", "G4102", "G3056")
CHAPTERS = ("Gen.1", "Gen.3", "Ps.119", "Num.7", "1Kgs.8", "Ezek.1", "Isa.53", "Luke.1", "Matt.26", "Rev.4", "Obad.1", "Dan.7")


def addresses():
    """Every kind the browser asks for"""
    yield from ("/", "/how.html", "/sw.js", "/js/main.js", "/css/read.css", "/fonts/hebrew.woff2", "/?verse=Gen.2.22", "/?word=H2617", "/?claim=16", "/?lesson=10", "/?exhibit=tsela", "/?find=rib")
    yield from (f"/data/{name}.json" for name in ("maps", "chapters", "books", "claims", "lessons", "exhibits"))
    yield from (f"/data/{kind}/{w}.json" for w in WORDS for kind in ("word", "card", "river"))
    yield from (f"/data/uses/book.0.{w}.json" for w in WORDS)
    yield from (f"/data/{kind}/{c}.json" for c in CHAPTERS for kind in ("chapter", "about", "pairs") if kind != "about" or c.split(".")[0] not in ("Luke", "Matt", "Rev"))
    yield from (f"/data/{kind}.json" for kind in ("verse/Gen.1.1", "verse/John.3.16", "verse/Esth.8.9", "bridge/Gen.3.16-Gen.4.7", "bridge/Ps.22.1-Matt.27.46", "visions/Ezek.1-Rev.4", "visions/Gen.1-John.1", "claim/16", "claim/355", "lesson/1", "lesson/55", "exhibit/tsela", "exhibit/mirrors", "exhibit/river47"))
    yield from (f"/find?q={q}" for q in ("mercy", "gen%202:22", "hesed", "the%20lord%20is%20my%20shepherd", "%D7%A6%D7%9C%D7%A2", "the", "and%20the%20earth"))
    yield from (f"/mine/{name}" for name in ("kept", "today", "notes", "done", "choices", "pairs", "reading", "verse?verse=Gen.1.1", "claims", "sides?number=2", "drill?kind=verb"))


def times(tries=3):
    """[(seconds, address)], slowest first. Each is asked three times and its best is taken, so that another program on the machine is not blamed on the book."""
    book = Alone().start()
    try:
        found = []
        for address in addresses():
            best = 9
            for _ in range(tries):
                began = time.perf_counter()
                status = book.ask(address)[0]
                best = min(best, time.perf_counter() - began)
            found.append((best, address, status))
        began = time.perf_counter()
        status = book.ask("/mine/answer", {"text": "eve ate an apple"})[0]
        return sorted([*found, (time.perf_counter() - began, "an answer, from the question to the last line", status)], reverse=True)
    finally:
        book.close()


class Speed(unittest.TestCase):
    def test_Q12_95_of_100_are_quick(self):
        found = times()
        self.assertGreater(len(found), 120)
        self.assertEqual([row for row in found if row[2] != 200], [])
        slow = [row for row in found if row[0] > MOST]
        self.assertLessEqual(len(slow) / len(found), 1 - SHARE, slow)
        self.assertLess(found[0][0], 15 * MOST, found[0])  # an answer tells each of its steps as it goes, so a wait is never a blank page


if __name__ == "__main__":
    rows = times()
    quick = sum(seconds <= .3 for seconds, *_ in rows)
    print(f"{quick} of {len(rows)} came in under 300 thousandths of a second. The slowest:")
    print(*(f"{seconds * 1000:5.0f}  {address}" for seconds, address, _ in rows[:10]), sep="\n")
    sys.exit(quick / len(rows) < SHARE)
