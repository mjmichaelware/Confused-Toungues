"""Atom Q-10: the plug is pulled while you write. What the book said it kept is kept, once, and it opens again. tests/agent_test.py does the same to the agent."""

import collections
import http.client
import random
import threading
import time
import unittest

from src.agent import log
from src.data.store import mine
from tests.alone import Alone

PULLS, WRITERS = 10, 4


class Plug(unittest.TestCase):
    def setUp(self):
        self.book = Alone()
        self.addCleanup(self.book.close)

    def test_Q10_ten_of_ten(self):
        kept, flying, lock, luck, landed = [], set(), threading.Lock(), random.Random(), 0

        def write(name):
            """One note after another, each kept in mind once the book said it has it, until the line goes dead."""
            n = 0
            while True:
                text = f"{name} {n}"
                with lock:
                    flying.add(text)
                try:
                    status, _, _ = self.book.ask("/mine/note", {"verse": "Gen.1.1", "text": text})
                except (OSError, http.client.HTTPException):
                    return
                with lock:
                    if status == 200:
                        kept.append(text)
                    flying.discard(text)
                n += 1

        for pull in range(PULLS):
            self.book.start()
            writers = [threading.Thread(target=write, args=(f"{pull}.{k}",)) for k in range(WRITERS)]
            for w in writers:
                w.start()
            before, until = len(kept), time.monotonic() + 10
            while len(kept) == before and time.monotonic() < until:  # until it is at work
                time.sleep(.001)
            time.sleep(luck.uniform(0, .2))
            with lock:
                landed += bool(flying)
            self.book.kill()
            for w in writers:
                w.join()
            own = mine(self.book.home / "mine.db")
            found = collections.Counter(r[0] for r in own.execute("SELECT text FROM note"))
            self.assertEqual(own.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertIsNone(log.check(own, whole=True))
            own.close()
            self.assertEqual([t for t in kept if found[t] != 1], [], f"pull {pull + 1}")  # nothing it said it had is gone or doubled
            self.assertLessEqual(set(found) - set(kept), flying)  # and nothing is there that nobody wrote
        self.assertGreaterEqual(landed, PULLS - 2)  # the plug was pulled in the middle of writing, not between two notes
        self.assertGreater(len(kept), PULLS)
        self.book.start()
        self.assertEqual(len(self.book.read("/mine/notes")["notes"]), sum(found.values()))


if __name__ == "__main__":
    unittest.main()
