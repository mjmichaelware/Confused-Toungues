"""Hebrew verses, the pieces inside each word, and the margin.

Only word elements that are direct children of a verse are counted. A reading in the margin sits
inside a note; it is kept beside the written word and is never a second word.
"""

import collections
import functools
import re
import xml.etree.ElementTree as ET

from src.data.books import all_books
from src.data.fetch import checked

OSIS = "{http://www.bibletechnologies.net/2003/OSIS/namespace}"
Word = collections.namedtuple("Word", "text lemma morph after written")
Piece = collections.namedtuple("Piece", "text number tag language")
JOINS = {"x-maqqef": "\u05BE", "x-sof-pasuq": "\u05C3", "x-paseq": " \u05C0", "x-pe": " \u05E4", "x-samekh": " \u05E1"}


def _verse_nodes():
    for book in all_books("hebrew"):
        for node in ET.parse(checked(f"wlc/{book.osis}.xml")).iter(OSIS + "verse"):
            if node.get("osisID"):
                yield node


@functools.cache
def verses():
    """[(verse id, [Word])] in book order. `after` is what stands between a word and the next."""
    out = []
    for node in _verse_nodes():
        words = []
        for child in node:
            if child.tag == OSIS + "w":
                words.append(Word("".join(child.itertext()), child.get("lemma") or "", child.get("morph") or "", "",
                                  child.get("type") == "x-ketiv"))
            elif child.tag == OSIS + "seg" and words and child.get("type") in JOINS:
                words[-1] = words[-1]._replace(after=words[-1].after + JOINS[child.get("type")])
        out.append((node.get("osisID"), words))
    return out


def word_count():
    return sum(len(words) for _, words in verses())


def split_word(word):
    """Text, number and tag cut on the slash, in step. Every piece has a tag; a missing text or number stays empty."""
    language, tags = word.morph[:1], word.morph[1:].split("/")
    numbers, texts = word.lemma.split("/"), word.text.split("/")
    out = []
    for index, tag in enumerate(tags):
        digits = re.search(r"\d+", numbers[index]) if index < len(numbers) else None
        out.append(Piece(texts[index] if index < len(texts) else "", int(digits.group()) if digits else None, tag, language))
    return out


def mismatches():
    """Words whose three lists differ in length, listed and not guessed at."""
    found = []
    for ref, words in verses():
        for position, word in enumerate(words, 1):
            if len({word.text.count("/") + 1, word.morph.count("/") + 1, word.lemma.count("/") + 1}) > 1:
                found.append((ref, position))
    return found


def margins():
    """[(verse, position of the first written word, written, read)]. Six are written but not read: `read` is empty."""
    found = []
    for node in _verse_nodes():
        position = 0
        for child in node:
            if child.tag == OSIS + "w":
                position += 1
            elif child.tag == OSIS + "note" and child.get("type") == "variant":
                written = " ".join("".join(x.itertext()) for x in child.findall(OSIS + "catchWord"))
                for rdg in child.findall(OSIS + "rdg"):
                    if rdg.get("type") == "x-qere":
                        words = ["".join(x.itertext()) for x in rdg.iter(OSIS + "w")]
                        found.append((node.get("osisID"), max(1, position - written.count(" ")), written, " ".join(words)))
    return found


def aramaic(words):
    """True when most words of a verse are Aramaic."""
    return sum(word.morph[:1] == "A" for word in words) * 2 > len(words)
