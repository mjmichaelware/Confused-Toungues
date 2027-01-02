"""English versions. King James words the translators added stand in [square brackets]: they are not in the
Hebrew or Greek and prove nothing."""

import collections
import functools
import re
import xml.etree.ElementTree as ET

from src.data import usfx
from src.data.books import all_books
from src.data.fetch import checked
from src.data.load_hebrew import OSIS


@functools.cache
def verses():
    """verse id -> text. Notes and headings are left out."""
    out, now = collections.defaultdict(list), None

    def walk(node, skip):
        nonlocal now
        if node.tag == OSIS + "verse":
            now = node.get("osisID") if node.get("sID") else None if node.get("eID") else now
        skip = skip or node.tag in (OSIS + "note", OSIS + "title")
        added = node.tag == OSIS + "transChange" and node.get("type") == "added"
        if now and not skip:
            out[now].append(("[" if added else "") + (node.text or ""))
        for child in node:
            walk(child, skip)
            if now and not skip and child.tail:
                out[now].append(child.tail)
        if added and now and not skip:
            out[now].append("]")

    walk(ET.parse(checked("eng-kjv.osis.xml")).getroot(), False)
    return {ref: " ".join("".join(bits).replace("¶", "").split()) for ref, bits in out.items()}


def added(text):
    """The words in brackets, in order."""
    return re.findall(r"\[([^\]]+)\]", text)


def plain(text):
    return text.replace("[", "").replace("]", "")


ENGLISH = {"kjv": ("King James", "eng-kjv.osis.xml"), "asv": ("American Standard Version, 1901", "eng-asv.zefania.xml"),
           "bbe": ("Bible in Basic English", "eng-bbe.usfx.xml"), "web": ("World English Bible", "eng-web.usfx.xml"),
           "bsb": ("Berean Standard Bible", "eng-bsb.usfx.xml")}


def later(code):
    """verse id -> text of a version after the King James that anyone may copy. A verse it leaves out is not there."""
    found = zefania(ENGLISH[code][1]) if "zefania" in ENGLISH[code][1] else usfx.verses(ENGLISH[code][1])
    return {ref: text for ref, text in found.items() if text != "[]"}


@functools.cache
def zefania(path):
    """verse id -> text, from a file that numbers its books 1 to 66"""
    names = {str(book.order): book.osis for book in all_books()}
    return {f"{names[book.get('bnumber')]}.{chapter.get('cnumber')}.{verse.get('vnumber')}": " ".join("".join(verse.itertext()).split())
            for book in ET.parse(checked(path)).iter("BIBLEBOOK") for chapter in book.iter("CHAPTER") for verse in chapter.iter("VERS")}
