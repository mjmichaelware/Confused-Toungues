"""Strong's 1890 Hebrew entries. A root that points nowhere is listed."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

LEX = "{http://openscriptures.github.com/morphhb/namespace}"


def entries(data):
    path = Path(data) / "lex" / "HebrewStrong.xml"
    out = []
    for node in ET.parse(path).iter(LEX + "entry"):
        word = node.find(LEX + "w")
        source = node.find(LEX + "source")
        meaning = node.find(LEX + "meaning")
        senses = []
        if meaning is not None:
            senses = ["".join(item.itertext()).strip() for item in meaning.iter(LEX + "def")]
        root = None
        if source is not None:
            pointed = source.find(LEX + "w")
            src = pointed.get("src") if pointed is not None else ""
            if re.fullmatch(r"H\d+", src or ""):
                root = int(src[1:])
        usage = node.find(LEX + "usage")
        renderings = " ".join("".join(usage.itertext()).split()) if usage is not None else ""
        out.append({
            "number": int(node.get("id")[1:]),
            "word": word.text or "" if word is not None else "",
            "sound": word.get("xlit") or "" if word is not None else "",
            "senses": [sense for sense in senses if sense],
            "renderings": renderings,
            "root": root,
        })
    return out


def broken_roots(rows):
    numbers = {row["number"] for row in rows}
    return [row["number"] for row in rows if row["root"] is not None and row["root"] not in numbers]
