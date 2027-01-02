"""The Clementine Vulgate, kept in its own numbers, with a map for the psalms, which it counts differently."""

import collections
import functools
import xml.etree.ElementTree as ET

from src.data.books import by_macula
from src.data.fetch import checked


def english_psalm(chapter):
    """The King James psalm that a Clementine psalm opens."""
    if chapter <= 9 or chapter >= 148:
        return chapter
    return {113: 114, 114: 116, 115: 116, 146: 147, 147: 147}.get(chapter, chapter + 1)


@functools.cache
def verses():
    """verse id in Latin numbers -> text"""
    out, chapter = collections.defaultdict(list), None
    for book in ET.parse(checked("lat-clementine.usfx.xml")).getroot().iter("book"):
        try:
            name, now = by_macula(book.get("id")).osis, None
        except KeyError:
            continue  # books outside the sixty-six
        for node in book.iter():
            if node.tag == "c":
                chapter, now = node.get("id"), None
            elif node.tag == "v":
                now = f"{name}.{chapter}.{node.get('id')}"
            elif node.tag == "ve":
                now = None
            if now and node.tail:
                out[now].append(node.tail)
    return {ref: " ".join("".join(bits).split()) for ref, bits in out.items()}
