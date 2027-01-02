"""Atom Q-03: one thing in one place. Functions, blocks of style and rows of data that say the same thing twice are found by their shape, whatever their names are."""

import ast
import collections
import json
import re
import unittest

from tests.lines_test import OURS, ROOT

LEAST = 5  # lines; shorter helpers look alike without being copies
# Two files that run where the other cannot be reached, and so say one thing twice. Each has a test that holds it to its twin.
TWINS = {frozenset({"web/js/away.js", "src/lex/search.py"}), frozenset({"web/js/away.js", "src/claim/find.py"})}
WORD = re.compile(r"""(?P<skip>//[^\n]*|/\*.*?\*/)|(?P<text>"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)|(?P<name>[A-Za-z_$][\w$]*)|(?P<number>\d[\w.]*)|(?P<line>\n)|(?P<mark>=>|[^\s\w])""", re.S)
KEEP = set("if else for while return const let of in new await async function class try catch finally throw switch case break continue typeof null true false yield".split())


class Plain(ast.NodeTransformer):
    """Names and texts do not matter, only what is done."""

    def visit_Name(self, node):
        return ast.Name("x", node.ctx)

    def visit_arg(self, node):
        return ast.arg("x", None)

    def visit_Constant(self, node):
        return ast.Constant(type(node.value).__name__)


def _said(node):
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)


def python(text):
    """(line, name, shape) of every function of a Python file"""
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.FunctionDef):
            body = [ast.unparse(part) for part in node.body if not _said(part)]
            if sum(part.count("\n") + 1 for part in body) >= LEAST:
                yield node.lineno, node.name, ast.dump(Plain().visit(ast.parse("\n".join(body))))


def script(text):
    """(line, name, shape) of every block that belongs to a function of a JavaScript file"""
    line, words = 1, []
    for m in WORD.finditer(text):
        kind, found = m.lastgroup, m[0]
        if kind not in ("skip", "line"):
            after_dot = words and words[-1][1] == "."
            words.append((line, found if kind == "mark" or found in KEEP or after_dot else {"text": '"', "number": "0"}.get(kind, "x"), found))
        line += found.count("\n")
    open_at = []
    for i, (at, shape, _) in enumerate(words):
        if shape == "{":
            open_at.append(i)
        elif shape == "}" and open_at:
            start = open_at.pop()
            if start and words[start - 1][1] in (")", "=>") and at - words[start][0] - 1 >= LEAST:
                yield words[start][0], " ".join(w[2] for w in words[max(0, start - 8):start]), " ".join(w[1] for w in words[start:i + 1])


def style(text):
    """(line, selector, rules) of every block of style with four rules or more"""
    text = re.sub(r"/\*.*?\*/", lambda m: "\n" * m[0].count("\n"), text, flags=re.S)
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", text):
        rules = sorted(rule.strip() for rule in m[2].split(";") if rule.strip())
        if len(rules) >= 4:
            yield text[:m.start(2)].count("\n") + 1, m[1].strip(), "; ".join(rules)


def rows(name, text):
    """(line, name, row) of a table of data"""
    if name.endswith(".json"):
        held = json.loads(text)
        if isinstance(held, list):
            for i, row in enumerate(held, 1):
                yield i, "row", json.dumps(row, sort_keys=True)
    else:
        for i, line in enumerate(text.splitlines(), 1):
            if len(line.split()) >= 8:
                yield i, "row", line


READERS = {".py": python, ".js": script, ".css": style}


def copies(files):
    """[[places]] of everything that is there twice. files is {name: text}."""
    found = collections.defaultdict(list)
    for name, text in files.items():
        end = name[name.rfind("."):]
        for line, what, shape in (rows(name, text) if end in (".json", ".txt") else READERS[end](text)):
            found[end, shape].append((name, line, what))
    return [places for places in found.values() if len(places) > 1 and frozenset(p[0] for p in places) not in TWINS]


def ours():
    places = [at for folder in OURS for at in (ROOT / folder).rglob("*") if at.suffix in READERS] + [ROOT / "bin" / "hebrew"]
    places += [*(ROOT / "src").rglob("*.json"), *(ROOT / "book" / "atoms").glob("*.txt"), *(ROOT / "book" / "parts").glob("*.txt"), *(ROOT / "tests" / "hand").glob("*.txt")]
    return {str(at.relative_to(ROOT)) + ("" if at.suffix else ".py"): at.read_text(encoding="utf-8") for at in places}


class Same(unittest.TestCase):
    def test_Q03_nothing_is_said_twice(self):
        self.assertEqual(copies(ours()), [])

    def test_Q03_a_planted_copy_is_found(self):
        mine = ours()
        for name, renamed in (("src/lex/refs.py", ("text", "given")), ("web/js/keep.js", ("name", "label")), ("web/css/read.css", (".", ".planted-")), ("src/claim/readings.json", ("", ""))):
            planted = mine | {"planted/" + name.replace("/", "_"): re.sub(rf"\b{renamed[0]}\b", renamed[1], mine[name]) if renamed[0].isalpha() else mine[name]}
            self.assertTrue(any(p[0].startswith("planted/") for places in copies(planted) for p in places), name)


if __name__ == "__main__":
    unittest.main()
