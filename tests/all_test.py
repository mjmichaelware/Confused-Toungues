"""Atom Q-19: one command, one answer. The runner is run on small folders of tests made for it."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ONE = "import unittest\n\nclass One(unittest.TestCase):\n    {}def test_Q99_{}(self):\n        {}\n"
GOOD = {"good_test.py": ONE.format("", "water_is_wet", "self.assertTrue(True)")}


class OneAnswer(unittest.TestCase):
    def setUp(self):
        room = tempfile.TemporaryDirectory()
        self.addCleanup(room.cleanup)
        self.root = Path(room.name).resolve()
        for name in ("tests/__main__.py", "release/tested.py"):
            (self.root / name).parent.mkdir(exist_ok=True)
            shutil.copy(ROOT / name, self.root / name)
            (self.root / name).with_name("__init__.py").touch()  # without it Python would go on and find the real tests, and they would run themselves without end
        (self.root / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
        self.around = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.assertEqual(Path(self.python("-c", "import tests, sys; sys.stdout.write(tests.__file__)").stdout).resolve().parents[1], self.root)

    def python(self, *words):
        return subprocess.run([sys.executable, "-B", *words], cwd=self.root, env=self.around, capture_output=True, text=True, timeout=30, check=False)

    def said(self, files, *words):
        for at in (self.root / "tests").glob("*_*.py"):
            if not at.name.startswith("__"):
                at.unlink()
        for name, text in files.items():
            (self.root / "tests" / name).write_text(text, encoding="utf-8")
        done = self.python("-m", "tests", *words)
        return done.returncode, done.stdout + done.stderr

    def passed(self):
        return self.python("-c", "from release import tested; print(tested.passed())").stdout.strip()

    def test_Q19_green_or_not_done(self):
        code, text = self.said(GOOD)
        self.assertIn("browser", text)  # there are no pages in this folder, so the browser has nothing to pass
        code, text = self.said(GOOD, "good_test")
        self.assertEqual((code, text.strip().splitlines()[-1]), (0, "All green: 1 tests in 1 files."))
        code, text = self.said(GOOD | {"bad_test.py": ONE.format("", "fire_is_cold", "self.assertEqual('hot', 'cold')")}, "good_test", "bad_test")
        self.assertEqual(code, 1)
        self.assertEqual(text.strip().splitlines()[-1], "Not done. The first thing wrong: Q-99 fire is cold. AssertionError: 'hot' != 'cold'")

    def test_Q19_nothing_is_left_out_in_silence(self):
        for name, text, want in (("broken_test.py", "import nothing_like_this\n", "ModuleNotFoundError"), ("empty_test.py", "x = 1\n", "NO TESTS RAN"), ("gone_test.py", "import os\nos._exit(0)\n", "It said nothing")):
            code, said = self.said(GOOD | {name: text}, "good_test", name[:-3])
            self.assertEqual(code, 1, name)
            self.assertIn(want, said, name)
        code, said = self.said({"lazy_test.py": ONE.format("@unittest.skip('later')\n    ", "later", "pass")}, "lazy_test")
        self.assertIn("Not run: 1 in lazy_test.", said)
        self.assertNotIn("All green", said)
        self.assertEqual(self.said({}, "no_such_test")[0], 1)

    def test_Q19_what_passed_is_this_state_and_no_other(self):
        self.python("-c", "from release import tested; tested.write(tested.state(), 7)")
        self.assertIn("'tests': 7", self.passed())
        (self.root / "README.md").write_text("one letter more", encoding="utf-8")
        self.assertEqual(self.passed(), "None")
        self.python("-c", "from release import tested; tested.write('another state', 7)")
        self.assertEqual(self.passed(), "None")  # files that changed while the tests ran were not tested


if __name__ == "__main__":
    unittest.main()
