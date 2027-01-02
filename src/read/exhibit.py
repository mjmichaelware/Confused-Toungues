"""One question, one picture, one page. An exhibit is written once, in web/exhibits; every word of the Bible and every count in it is put in from the database."""

import functools
import json
import re
from pathlib import Path

from src.claim.fill import fill
from src.data.books import title
from src.link import chance
from src.read import shown

HERE = Path(__file__).resolve().parents[2] / "web" / "exhibits"
SPOT = re.compile(r"\{(w|v|n):([\w.]+)\}")


@functools.cache
def _all():
    """name -> the exhibit as it was written, in order"""
    rows = {at.stem: json.loads(at.read_text(encoding="utf-8")) for at in HERE.glob("*.json")}
    return dict(sorted(rows.items(), key=lambda r: r[1]["number"]))


def _number(path):
    held = chance.numbers()
    for key in path.split("."):
        held = held[key]
    return f"{held:,}"


def pieces(db, text):
    """A line of an exhibit as a list: plain text, ["word", code, form, sound] and ["verse", ref, title]. {H6763} is a count, {n:same_order.real} a measured number."""
    out = []
    for i, bit in enumerate(SPOT.split(fill(db, text))):
        if i % 3 == 0:
            out.append(bit)
        elif i % 3 == 1:
            kind = bit
        elif kind == "n":
            out.append(_number(bit))
        elif kind == "v":
            out.append(["verse", bit, title(bit)])
        else:
            row = db.execute("SELECT form, sound FROM lemma WHERE language = ? AND number = ?", (bit[0], int(bit[1:]))).fetchone()
            out.append(["word", bit, row["form"], row["sound"]])
    return [bit for bit in out if bit]


def get(db, name):
    """The whole exhibit, or None."""
    every = list(_all())
    if name not in every:
        return None
    given, at = _all()[name], every.index(name)
    return {"name": name, "title": given["title"], "say": [pieces(db, line) for line in given["say"]], "show": [shown.fill(db, block) for block in given["show"]], "not": pieces(db, given["not"]),
            "go": given["go"], "source": given["source"], "near": [[n, _all()[n]["title"]] if n else None for n in (every[at - 1] if at else None, every[at + 1] if at + 1 < len(every) else None)]}


def listing(db):
    """[[name, title, one line]] in order"""
    return [[name, given["title"], given["line"]] for name, given in _all().items()]
