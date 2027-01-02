"""Atom Q-02: no file of code is longer than 500 lines, and no table of data hides in one."""

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOST, WIDEST = 500, 400  # lines in a file, letters in a line
OURS = ("src", "bin", "web", "tests", "tools", "release")
CODE = {".py", ".js", ".cjs", ".css", ".html", ".sql", ".glsl", ""}


def code(root=ROOT):
    """[(lines, name)], the longest first"""
    found = [at for folder in OURS for at in (root / folder).rglob("*") if at.is_file() and at.suffix in CODE and "__pycache__" not in at.parts]
    return sorted(((at.read_text(encoding="utf-8").count("\n"), str(at.relative_to(root))) for at in found), reverse=True)


class Lines(unittest.TestCase):
    def test_Q02_no_file_over_500_lines(self):
        longest, name = code()[0]
        self.assertLessEqual(longest, MOST, f"the longest file is {name}")
        self.assertGreater(len(code()), 150)

    def test_Q02_the_heart_of_the_agent_is_small(self):
        self.assertLessEqual(dict((name, n) for n, name in code())["src/agent/kernel.py"], 160)

    def test_Q02_short_files_are_not_made_of_endless_lines(self):
        for _, name in code():
            for at, line in enumerate((ROOT / name).read_text(encoding="utf-8").splitlines(), 1):
                self.assertLessEqual(len(line), WIDEST, f"{name}:{at}")

    def test_Q02_data_lives_in_files_of_data(self):
        """A table of more than sixty rows written into a program belongs in a file of its own."""
        for _, name in code():
            if name.endswith(".py") and not name.startswith("tools/"):
                for node in ast.walk(ast.parse((ROOT / name).read_text(encoding="utf-8"))):
                    if isinstance(node, (ast.Dict, ast.List, ast.Tuple, ast.Set)):
                        self.assertLessEqual(node.end_lineno - node.lineno, 60, f"{name}:{node.lineno}")


if __name__ == "__main__":
    unittest.main()
