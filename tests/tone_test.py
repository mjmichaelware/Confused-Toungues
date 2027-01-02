"""Atom Q-15: the voice stays flat in every line that somebody may read, wherever it is written."""

import ast
import html
import json
import re
import unittest

from src.claim import tone
from src.claim.read import claims
from tests.lines_test import ROOT
from tests.same_test import WORD

CURLY = re.compile("“[^”]*”")
# Lines of the book that are not its voice: verses, what people say, and lists of Hebrew words with their meanings, where dumb and stupid are what a word means.
OTHERS = re.compile(r"(KJV|KING JAMES|ENGLISH|ALSO|#### ASK-\d+)\b|.*[\u05D0-\u05EA]")
LISTS = {"src/claim/tone.py", "src/agent/fence.py"}  # the lists of words to stay away from, and of what hurt people write


def strings(held):
    """Every text inside a file of data"""
    if isinstance(held, str):
        yield held
    elif isinstance(held, (list, dict)):
        for part in held.values() if isinstance(held, dict) else held:
            yield from strings(part)


def written():
    """(where, line) for all the text there is"""
    for at in [*(ROOT / "src").rglob("*.py"), ROOT / "bin" / "hebrew", *(ROOT / "release").glob("*.py")]:
        name = str(at.relative_to(ROOT))
        if name not in LISTS:
            for node in ast.walk(ast.parse(at.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    yield f"{name}:{node.lineno}", node.value
    for at in (ROOT / "web" / "js").rglob("*.js"):
        for m in WORD.finditer(at.read_text(encoding="utf-8")):
            if m.lastgroup == "text":
                yield at.name, m[0][1:-1]
    for at in (ROOT / "web").glob("*.html"):
        text = re.sub(r"<(style|script).*?</\1>|<[^>]+>", " ", at.read_text(encoding="utf-8"), flags=re.S)
        yield at.name, html.unescape(text)
    for at in [*ROOT.glob("*.md"), *(ROOT / "src").rglob("*.md"), *(ROOT / "release").glob("*.md"), *(ROOT / "tests").glob("*.md")]:
        for i, line in enumerate(at.read_text(encoding="utf-8").splitlines(), 1):
            yield f"{at.name}:{i}", line
    people = {c["claim"] for c in claims()}
    for at in [*(ROOT / "web" / "exhibits").glob("*.json"), *(ROOT / "src" / "lex").glob("*.json"), *(ROOT / "src" / "claim").glob("read*.json"), *(ROOT / "src" / "claim").glob("man*.json"), *(ROOT / "src" / "read").glob("*.json"), *(ROOT / "src" / "learn").glob("*.json")]:
        for line in strings(json.loads(at.read_text(encoding="utf-8"))):
            if line not in people:
                yield at.name, line
    for i, line in enumerate((ROOT / "docs" / "Hebrew_Book_of_Knowledge.txt").read_text(encoding="utf-8").splitlines(), 1):
        if not OTHERS.match(line.lstrip("- ")):
            yield f"the book:{i}", line


class Tone(unittest.TestCase):
    def test_Q15_the_list_is_empty(self):
        every = list(written())
        self.assertGreater(len(every), 25_000)
        self.assertEqual([(at, tone.voice(CURLY.sub("", line)), line[:100]) for at, line in every if tone.voice(CURLY.sub("", line))], [])

    def test_Q15_a_planted_line_is_found(self):
        for line in ("Only a stupid reader thinks so.", "This proves once and for all what Isaiah meant.", "You must believe this.", 'He said "fool", and everyone knows he was right.'):
            self.assertTrue(tone.voice(line), line)


if __name__ == "__main__":
    unittest.main()
