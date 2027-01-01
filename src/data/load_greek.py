"""The tagged Greek New Testament. A hash is checked before the file is read.

Words printed in double brackets are marked. John 7:53 to 8:11 is one of those spans.
"""

import csv
import io
import re
from pathlib import Path

from src.data.books import by_macula
from src.data.fetch import gate

_WORD = re.compile(r'<w ref="([^"]+)"')


def bracketed_words(xml_bytes):
    """Word ids sitting between ⟦ and ⟧."""
    text = xml_bytes.decode("utf-8")
    found = set()
    start = 0
    while True:
        left = text.find("⟦", start)
        if left < 0:
            break
        right = text.find("⟧", left)
        found.update(_WORD.findall(text[left:right]))
        start = right + 1
    return found


def verse_id(ref):
    """'JHN 7:53!1' -> 'John.7.53'."""
    base = ref.split("!")[0]
    macula, cv = base.split(" ")
    chapter, verse = cv.split(":")
    return f"{by_macula(macula).osis}.{chapter}.{verse}"


def read(tsv_path, tsv_hash, tei):
    """tei is a list of (path, sha256). Nothing is parsed before its hash matches."""
    raw = gate(tsv_path, tsv_hash)
    doubtful = set()
    for path, digest in tei:
        doubtful |= bracketed_words(gate(path, digest))
    words = []
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8")), delimiter="\t", quoting=csv.QUOTE_NONE)
    for row in reader:
        number = "".join(ch for ch in (row.get("strong") or "") if ch.isdigit())
        words.append({
            "ref": row["ref"],
            "verse": verse_id(row["ref"]),
            "text": row["text"] or "",
            "after": row["after"] or "",
            "lemma": row["lemma"] or "",
            "number": int(number) if number else None,
            "gloss": (row.get("english") or row.get("gloss") or "").strip(),
            "morph": row.get("morph") or "",
            "doubtful": row["ref"] in doubtful,
        })
    return words


def verses(words):
    """One row per verse, in file order. Doubtful if any word in it is."""
    order = []
    found = {}
    for word in words:
        verse = word["verse"]
        if verse not in found:
            found[verse] = {"id": verse, "words": [], "doubtful": False}
            order.append(verse)
        found[verse]["words"].append(word)
        if word["doubtful"]:
            found[verse]["doubtful"] = True
    return [found[verse] for verse in order]
