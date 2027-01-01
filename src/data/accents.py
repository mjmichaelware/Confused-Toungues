"""Thirty-one chant marks. The main rest is etnahta, U+0591.

Poetic books (Job, Psalms, Proverbs) use some of the same signs
at other ranks. The tree is built from the strongest mark down.
"""

MARKS = (
    (0x0591, "etnahta", 1, "disjunctive"),
    (0x0592, "segolta", 2, "disjunctive"),
    (0x0593, "shalshelet", 2, "disjunctive"),
    (0x0594, "zaqef qatan", 3, "disjunctive"),
    (0x0595, "zaqef gadol", 3, "disjunctive"),
    (0x0596, "tipeha", 4, "disjunctive"),
    (0x0597, "revia", 5, "disjunctive"),
    (0x0598, "zarqa", 6, "disjunctive"),
    (0x0599, "pashta", 6, "disjunctive"),
    (0x059A, "yetiv", 6, "disjunctive"),
    (0x059B, "tevir", 7, "disjunctive"),
    (0x059C, "geresh", 8, "disjunctive"),
    (0x059D, "geresh muqdam", 8, "disjunctive"),
    (0x059E, "gershayim", 8, "disjunctive"),
    (0x059F, "qarney para", 8, "disjunctive"),
    (0x05A0, "telisha gedola", 9, "disjunctive"),
    (0x05A1, "pazer", 9, "disjunctive"),
    (0x05A2, "atnah hafukh", 4, "disjunctive"),
    (0x05A3, "munah", 20, "conjunctive"),
    (0x05A4, "mahapakh", 20, "conjunctive"),
    (0x05A5, "merkha", 20, "conjunctive"),
    (0x05A6, "merkha kefula", 20, "conjunctive"),
    (0x05A7, "darga", 20, "conjunctive"),
    (0x05A8, "qadma", 20, "conjunctive"),
    (0x05A9, "telisha qetana", 20, "conjunctive"),
    (0x05AA, "yerah ben yomo", 20, "conjunctive"),
    (0x05AB, "ole", 10, "disjunctive"),
    (0x05AC, "iluy", 10, "disjunctive"),
    (0x05AD, "dehi", 10, "disjunctive"),
    (0x05AE, "zinor", 10, "disjunctive"),
    (0x05AF, "masora circle", 30, "masora"),
)

BY_CHAR = {chr(code): {"name": name, "rank": rank, "system": system} for code, name, rank, system in MARKS}
POETIC = {"Job", "Ps", "Prov"}
ATNAH = "\u0591"


def marks_in(text):
    return [char for char in text if char in BY_CHAR]


def prose_atnah(rows):
    """Share of prose verses whose one main rest is etnahta, and that it is once."""
    prose = [(ref, words) for ref, words in rows if ref.split(".")[0] not in POETIC]
    once = 0
    for _, words in prose:
        count = sum(word["text"].count(ATNAH) for word in words)
        if count == 1:
            once += 1
    return once, len(prose)


def _strongest(words):
    best = None
    for index, word in enumerate(words):
        for char in marks_in(word["text"]):
            rank = BY_CHAR[char]["rank"]
            if BY_CHAR[char]["system"] != "disjunctive":
                continue
            if best is None or rank < best[0]:
                best = (rank, index, char)
    return best


def tree(words):
    """A tree of twos. Each cut is after the strongest disjunctive."""
    found = _strongest(words)
    if found is None or len(words) < 2:
        return {"words": words}
    _, index, mark = found
    # The cut is after the word that carries the mark.
    if index <= 0:
        return {"words": words, "mark": mark}
    if index >= len(words) - 1:
        return {"mark": mark, "left": tree(words[: index + 1]), "right": {"words": words[index + 1 :]}} if index < len(words) - 1 else {"words": words, "mark": mark}
    return {"mark": mark, "left": tree(words[: index + 1]), "right": tree(words[index + 1 :])}


def split_after(words):
    """The first cut: words up to and including the strongest mark."""
    found = _strongest(words)
    if not found:
        return words, []
    _, index, _ = found
    return words[: index + 1], words[index + 1 :]
