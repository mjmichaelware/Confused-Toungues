"""Strong's 1890 Hebrew dictionary: number, word, sound, senses, King James renderings, and the root it guesses at."""

import functools
import re
import xml.etree.ElementTree as ET

from src.data.fetch import checked

LEX = "{http://openscriptures.github.com/morphhb/namespace}"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def _flat(node):
    return " ".join("".join(node.itertext()).split()) if node is not None else ""


@functools.cache
def entries():
    """number -> dict. `language` is arc for Aramaic words."""
    out = {}
    for node in ET.parse(checked("HebrewStrong.xml")).iter(LEX + "entry"):
        word, source, meaning = (node.find(LEX + tag) for tag in ("w", "source", "meaning"))
        pointed = source.find(LEX + "w") if source is not None else None
        root = pointed.get("src") if pointed is not None else None
        out[int(node.get("id")[1:])] = {
            "word": word.text or "", "xlit": word.get("xlit") or "", "language": word.get(LANG) or "",
            "senses": [s for x in (meaning.iter(LEX + "def") if meaning is not None else []) if (s := _flat(x))],
            "renderings": _flat(node.find(LEX + "usage")).rstrip("."), "source": _flat(source), "line": " ".join(x for x in (_flat(source), _flat(meaning)) if x),
            "root": int(root[1:]) if re.fullmatch(r"H\d+", root or "") else None}
    return out


def broken_roots():
    """Entries whose root points at a number that is not in the list."""
    return sorted(n for n, e in entries().items() if e["root"] is not None and e["root"] not in entries())


def king_james(line):
    """The dictionary's list of King James renderings, without its signs and its brackets inside brackets."""
    flat = re.sub(r"[×+]", "", line)
    while (less := re.sub(r"\([^()]*\)", "", flat)) != flat:
        flat = less
    return [y for x in re.split("[,;]", re.sub("[()]", "", flat)) if (y := " ".join(x.split()).strip("."))]
