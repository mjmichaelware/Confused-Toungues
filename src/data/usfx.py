"""One reader for every Bible kept in the USFX format: the Vulgate and two modern English versions."""

import collections
import functools
import xml.etree.ElementTree as ET

from src.data.books import by_macula
from src.data.fetch import checked

NOT_TEXT = {"f", "x", "s", "d", "h", "toc", "id", "ide", "cl", "cp", "r", "mr", "sr", "fig", "vp", "qa", "k"}  # notes, headings, titles


@functools.cache
def verses(path):
    """verse id in the file's own numbers -> text"""
    out, now = collections.defaultdict(list), None

    def walk(node, name, chapter):
        nonlocal now
        for child in node:
            if child.tag == "c":
                chapter, now = child.get("id"), None
            elif child.tag == "v":
                now = f"{name}.{chapter}.{child.get('id')}"
            elif child.tag == "ve":
                now = None
            elif child.tag not in NOT_TEXT:
                if now and child.text:
                    out[now].append(child.text)
                chapter = walk(child, name, chapter)
            if child.tag in ("p", "q", "b"):
                out[now].append(" ") if now else None
            if now and child.tail:
                out[now].append(child.tail)
        return chapter

    for book in ET.parse(checked(path)).getroot().iter("book"):
        try:
            name, now = by_macula(book.get("id")).osis, None
        except KeyError:
            continue  # books outside the sixty-six
        walk(book, name, None)
    text = {ref: " ".join("".join(bits).split()) for ref, bits in out.items()}
    return {ref: line for ref, line in text.items() if line}
