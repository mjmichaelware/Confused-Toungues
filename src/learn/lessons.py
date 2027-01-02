"""The lessons, read from the book's own text, with every Hebrew form in them looked up in the Bible."""

import collections
import functools
import re
from pathlib import Path

from src.data.clean import reading
from src.data.load_hebrew import verses
from src.lex.sound import say, say_word

TEXT = Path(__file__).resolve().parents[2] / "book" / "parts" / "30_lessons.txt"
FORM = re.compile(r"\{f:([^{}]+)\}")
PAST = ("qp", "pp", "hp", "Np")  # stems whose past form has the vowel a before a silent shewa
MUST = {"needs": "NEEDS", "contrast": "CONTRAST", "done": "DONE WHEN"}

Found = collections.namedtuple("Found", "number sound verse")


class BadLesson(Exception):
    """A lesson that cannot be used as it stands, and why."""


def parse(text):
    """[{number, section, title, needs, lines: [(head, text)], at}]. A line without a head, such as a table row, has an empty one."""
    out, section = [], ""
    for place, line in enumerate(text.splitlines(), 1):
        head = re.match(r"#### LES-(\d+) (.+)", line)
        if head:
            out.append({"number": int(head[1]), "section": section, "title": head[2], "needs": [], "lines": [], "at": place})
        elif line.startswith("## "):
            section = line[3:]
        elif line.strip() and out and not line.startswith("#"):
            name = re.match(r"([A-Z][A-Z ]+): (.+)", line)
            if name and name[1] == "NEEDS":
                out[-1]["needs"] = [int(n) for n in re.findall(r"LES-(\d+)", name[2])]
                out[-1]["said"] = True
            else:
                out[-1]["lines"].append((name[1], name[2]) if name else ("", line))
    return out


@functools.cache
def lessons():
    return parse(TEXT.read_text(encoding="utf-8"))


def missing(lesson):
    """What a lesson lacks. Every one says what it needs, sets two things side by side, and says when it is done."""
    heads = {head for head, _ in lesson["lines"]} | ({"NEEDS"} if lesson.get("said") else set())
    return [name for name, head in MUST.items() if head not in heads]


@functools.cache
def written():
    """Every written word and every joined piece of one, without chant marks -> Found. The commonest word with that look comes first."""
    seen, first = collections.defaultdict(collections.Counter), {}
    for ref, words in verses():
        for w in words:
            bits, numbers = w.text.split("/"), w.lemma.split("/")
            for i in range(len(bits)):
                for j in range(i + 1, len(bits) + 1):
                    look, whole = reading("".join(bits[i:j])), j - i == len(bits)
                    number = next((int(d[0]) for n in reversed(numbers[i:j]) if (d := re.search(r"\d+", n))), None)
                    seen[look][number] += 1
                    if look not in first:
                        first[look] = say_word(w.text, w.morph) if whole else say("".join(bits[i:j]), w.morph[2:4] in PAST), ref
    return {look: Found(count.most_common(1)[0][0], *first[look]) for look, count in seen.items()}


def forms(lesson):
    return [f for _, line in lesson["lines"] for f in FORM.findall(line)]


def unwritten(lesson):
    """Forms that stand nowhere in the Hebrew Bible: a slip of the pen, or something made up."""
    return [f for f in forms(lesson) if reading(f) not in written()]


def order(every):
    """The lessons sorted so that each comes after the ones it needs. Ties keep the book's order; a loop is refused."""
    by, done, out = {x["number"]: x for x in every}, set(), []
    lost = [(x["number"], n) for x in every for n in x["needs"] if n not in by]
    if lost:
        raise BadLesson(f"Lesson {lost[0][0]} needs lesson {lost[0][1]}, which is not there")
    while len(out) < len(every):
        ready = next((x for x in every if x["number"] not in done and done.issuperset(x["needs"])), None)
        if not ready:
            raise BadLesson(f"These lessons need each other: {sorted(set(by) - done)}")
        done.add(ready["number"])
        out.append(ready["number"])
    return out
