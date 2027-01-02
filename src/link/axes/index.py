"""Reads every axis in this folder. No axis is known by name here: put a file in the folder and it works."""

import json
from pathlib import Path

FOLDER = Path(__file__).parent
SHAPE = json.loads((FOLDER / "shape.json").read_text(encoding="utf-8"))
NOT_AXES = {"shape.json", "hand.json"}


class BadAxis(Exception):
    """A file that does not have the shape."""


def _check(path, axis):
    def need(where, found, keys, may=()):
        if not isinstance(found, dict) or set(found) - set(keys) - set(may) or set(keys) - set(found):
            raise BadAxis(f"{path.name}: {where} needs {', '.join(keys)} and may have {', '.join(may) or 'nothing more'}")

    need("the file", axis, SHAPE["file"])
    if axis["axis"] != path.stem or len(axis["poles"]) != 2:
        raise BadAxis(f"{path.name}: the axis must be named like its file and have two poles")
    for pole in axis["poles"]:
        need("a pole", pole, SHAPE["pole"])
        if not pole["words"]:
            raise BadAxis(f"{path.name}: the pole {pole['name']} has no words")
        for word in pole["words"]:
            need(f"a word of {pole['name']}", word, SHAPE["word"], SHAPE["may"])
    both = {w["word"] for w in axis["poles"][0]["words"]} & {w["word"] for w in axis["poles"][1]["words"]}
    if both:
        raise BadAxis(f"{path.name}: {sorted(both)} stand on both poles. Such a word goes in the notes")
    return axis


def axes(folder=FOLDER):
    """Every axis, by name."""
    return {path.stem: _check(path, json.loads(path.read_text(encoding="utf-8"))) for path in sorted(Path(folder).glob("*.json")) if path.name not in NOT_AXES}


def hand(folder=FOLDER):
    return json.loads((Path(folder) / "hand.json").read_text(encoding="utf-8"))
