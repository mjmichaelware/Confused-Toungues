"""Hebrew verses, the pieces inside a word, and the margin.

Only word elements that are direct children of a verse are counted.
A qere in a note is stored beside the ketiv and is not a second word.
"""

import xml.etree.ElementTree as ET
from pathlib import Path

from src.data.books import all_books
from src.data.clean import letters

OSIS = "{http://www.bibletechnologies.net/2003/OSIS/namespace}"


def _books():
    return [book.osis for book in all_books() if book.testament == "hebrew"]


def _verse_file(data, book):
    return Path(data) / "oshb" / "wlc" / f"{book}.xml"


def verses(data):
    """List of (osis id, direct child words)."""
    out = []
    for book in _books():
        for node in ET.parse(_verse_file(data, book)).iter(OSIS + "verse"):
            if not node.get("osisID"):
                continue
            words = []
            for child in list(node):
                if child.tag != OSIS + "w":
                    continue
                words.append({
                    "text": "".join(child.itertext()),
                    "lemma": child.get("lemma") or "",
                    "morph": child.get("morph") or "",
                    "ketiv": child.get("type") == "x-ketiv",
                })
            out.append((node.get("osisID"), words))
    return out


def word_count(rows):
    return sum(len(words) for _, words in rows)


def split_word(word):
    """Split number and tag on the slash, in step.

    The written word often has fewer slashes than the tag. That is a mismatch
    and it is returned, not guessed. Every piece that is returned has a tag.
    """
    morph = word["morph"]
    lang = morph[:1] if morph else ""
    tags = morph[1:].split("/") if len(morph) > 1 else []
    lemmas = word["lemma"].split("/") if word["lemma"] else []
    texts = word["text"].split("/")
    mismatch = len(tags) != len(lemmas) or ("/" in word["text"] and len(texts) != len(tags))
    pieces = []
    for index, tag in enumerate(tags):
        lemma = lemmas[index] if index < len(lemmas) else ""
        text = texts[index] if index < len(texts) else ""
        digits = "".join(char for char in lemma if char.isdigit())
        pieces.append({
            "text": text,
            "lemma": int(digits) if digits else None,
            "tag": tag,
            "lang": lang,
        })
    return pieces, mismatch


def mismatches(rows):
    found = []
    for ref, words in rows:
        for position, word in enumerate(words, start=1):
            _, bad = split_word(word)
            if bad or any(not piece["tag"] for piece in split_word(word)[0]):
                found.append(f"{ref}:{position}")
    return found


def margins(data):
    """Ketiv and qere, both stored. The written word stays in the verse count."""
    found = []
    for book in _books():
        for node in ET.parse(_verse_file(data, book)).iter(OSIS + "verse"):
            if not node.get("osisID"):
                continue
            ref = node.get("osisID")
            for note in node.iter(OSIS + "note"):
                for reading in note.iter(OSIS + "rdg"):
                    if reading.get("type") != "x-qere":
                        continue
                    written = "".join(catch.itertext()) if (catch := note.find(OSIS + "catchWord")) is not None else ""
                    read = "".join(reading.itertext())
                    found.append({
                        "verse": ref,
                        "ketiv": written,
                        "qere": read,
                        "letters": letters(written),
                    })
    return found
