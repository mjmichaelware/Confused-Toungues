"""The agent's only hands. Each tool says what it takes, what it gives back and which leave it needs; anything of another shape is refused before it runs."""

import functools
import re
from collections.abc import Callable
from dataclasses import dataclass

from src.agent import permit
from src.claim import find, packet
from src.data.store import connect
from src.link import bridge, chance
from src.lex import page, refs, search
from src.read import margin


class WrongShape(ValueError):
    """What was given, or what came back, is not what the table says."""


TAKES = {"text": lambda v: isinstance(v, str) and 0 < len(v.strip()) <= 300,
         "verse": lambda v: isinstance(v, str) and bool(re.fullmatch(r"[1-4]?[A-Z][A-Za-z]{1,8}\.\d{1,3}\.\d{1,3}", v)),
         "word": lambda v: isinstance(v, str) and bool(re.fullmatch(r"[HG]\d{1,5}", v)),
         "claim": lambda v: isinstance(v, int) and not isinstance(v, bool) and 0 < v < 100000,
         "verses": lambda v: isinstance(v, list) and len(v) <= 5 and all(map(TAKES["verse"], v)),
         "words": lambda v: isinstance(v, list) and len(v) <= 5 and all(map(TAKES["word"], v))}


@dataclass(frozen=True)
class Tool:
    says: str  # one line, for a person and for a model alike
    takes: dict  # name: shape
    gives: tuple  # the keys of the record it returns, or of each record in its list
    run: Callable
    leave: str = "read"


@functools.lru_cache(maxsize=1)
def _finder(path):
    """Its own open file, kept for as long as the program runs: getting it ready once is enough."""
    return bridge.Finder(connect(path, readonly=True))


def _bridge(db, a, b):
    found, rate = _finder(db.execute("PRAGMA database_list").fetchone()["file"]).bridge(a, b), chance.numbers()["bridge"]
    return found | {"id": f"bridge:{a}:{b}", "by_luck": [rate["bridged_by_luck"], rate["random_pairs"]], "says": bridge.no(found, rate) if found["state"] == bridge.NONE else ""}


def _gather(db, text, verses, words, how):
    return packet.about(db, text, verses, words, how, find.find(db, text))


def _place(db, text):
    return [{"verse": v} for place, _, _ in refs.find_all(text) for v in refs.verses(db, place)[:3]]


def _example(db, code):
    """The verse a word's own page opens with, or the first that holds it."""
    body = page.get(db, code[0], int(code[1:]))
    if not body:
        return None
    first = next(iter(body["uses"].items()), None)
    return {"verse": body["example"]["verse"] if body.get("example") else f"{first[0]}.{first[1][0]}"} if first else None


FACTS = ("state", "claim", "verses", "words", "links", "others")
TOOLS = {
    "find_claim": Tool("Find what people say that is nearest to a line.", {"text": "text"}, ("number", "claim", "score"), find.find),
    "find_place": Tool("Find the verses a line names.", {"text": "text"}, ("verse",), _place),
    "find_verse": Tool("Find the verses whose English is nearest to a line.", {"text": "text"}, ("id", "text"), search.verses),
    "find_word": Tool("Find a Hebrew or Greek word by letters, sound, meaning or number.", {"text": "text"}, ("language", "number", "word", "gloss", "count"), search.words),
    "verse": Tool("Open one verse.", {"ref": "verse"}, ("id", "title", "words", "versions", "source"), packet.verse),
    "word": Tool("Open one word with its count, its books and its partners.", {"code": "word"}, ("id", "word", "gloss", "count", "books", "partners", "source"), packet.word),
    "example": Tool("Find a verse that shows a word.", {"code": "word"}, ("verse",), _example),
    "claim": Tool("Open one checked answer.", {"number": "claim"}, (*FACTS, "says", "does_not", "argued"), packet.for_claim),
    "gather": Tool("Gather the facts about verses and words nobody has written an answer for.", {"text": "text", "verses": "verses", "words": "words", "how": "text"}, FACTS, _gather),
    "ties": Tool("List what a verse is tied to, with the odds.", {"ref": "verse"}, ("links", "more"), margin.ties),
    "bridge": Tool("Look for a road between two verses.", {"a": "verse", "b": "verse"}, ("id", "state", "by_luck"), _bridge),
}


def call(mine, db, name, **given):
    """Run one tool. Its name, its leave, what goes in and what comes out are all checked. None means that there is no such thing."""
    tool = TOOLS.get(name)
    if not tool:
        raise WrongShape(f"There is no tool called {name}.")
    permit.check(mine, tool.leave)
    if given.keys() != tool.takes.keys():
        raise WrongShape(f"{name} takes {', '.join(tool.takes)}.")
    for key, shape in tool.takes.items():
        if not TAKES[shape](given[key]):
            raise WrongShape(f"{key} of {name} has to be a {shape}.")
    found = tool.run(db, **given)
    if found is not None and not all(isinstance(row, dict) and all(key in row for key in tool.gives) for row in (found if isinstance(found, list) else [found])):
        raise WrongShape(f"{name} gave back something else than {', '.join(tool.gives)}.")
    return found
