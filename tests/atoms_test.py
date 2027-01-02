"""Atom Q-01: the plan is data, so it is tested like data."""

import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import atoms  # noqa: E402
import status  # noqa: E402

PLAN = atoms.load()


def with_changed(number, **given):
    """The plan with one atom altered."""
    return mock.patch.object(atoms, "load", lambda: (PLAN[0], [a | given if a["id"] == number else a for a in PLAN[1]]))


class Plan(unittest.TestCase):
    def test_Q01_no_orphan_and_no_loop(self):
        self.assertEqual(atoms.problems(), [])
        self.assertEqual(len(PLAN[1]), 314)
        for a in PLAN[1]:
            for field in ("title", "path", "research", "build", "watch", "done"):
                self.assertTrue(a[field], (a["id"], field))
            self.assertTrue(a["needs"] or a["start"] or atoms.callers()[a["id"]], a["id"])
            self.assertGreater(len(a["done"].split()), 1, a["id"])  # what has to be true before it is done

    def test_Q01_planted_faults_are_found(self):
        for change, said in (({"needs": ["S-999"]}, "which does not exist"), ({"title": "PinTable"}, "two atoms are called"), ({"lines": 900}, "is planned at")):
            with with_changed("X-04", **change):
                self.assertTrue(any(said in line for line in atoms.problems()), change)
        with with_changed("S-001", needs=["S-025"]), self.assertRaisesRegex(ValueError, "loop among"):
            atoms.problems()

    def test_Q01_done_means_a_file_and_a_test(self):
        """The count on the first page is made from the files, and the page holds what was counted."""
        have = status.done()
        for _, number, _, path in status.atoms():
            self.assertTrue(number not in have or (ROOT / path).exists(), number)
        shown = re.search(r"<!-- status.*?-->\n(.*?)\n<!-- end status -->", (ROOT / "README.md").read_text(encoding="utf-8"), re.S)[1]
        self.assertEqual(shown.splitlines(), status.table(), "run python3 tools/status.py --write")
        with mock.patch.object(status, "atoms", lambda: [("S", "S-001", "PinTable", "src/data/nowhere.py")]):
            self.assertEqual(status.done(), set())  # named by a test, and still not done, for its file is not there

    def test_Q16_people_are_asked_and_no_program_answers_for_them(self):
        beginners, askers, listeners = status.people()
        for rows in (beginners, askers):
            self.assertTrue(all(len(row) == 5 and re.match(r"20\d\d-\d\d-\d\d$", row[0]) and row[2] in ("yes", "no") for row in rows), rows)
        enough = all(len(rows) >= 5 and sum(row[2] == "yes" for row in rows[-5:]) >= 4 for rows in (beginners, askers)) and bool(listeners)
        self.assertEqual("8" not in status.PERSON, enough)  # the last gate is open until ten people have tried it


if __name__ == "__main__":
    unittest.main()
