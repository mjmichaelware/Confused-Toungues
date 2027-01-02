"""The chant marks. Each cuts a verse in two or joins a word to the next; read in order of strength they make a tree of twos.

Job, Psalms and Proverbs use some of the same signs with other names and strengths, so each mark has two entries.
"""

import collections
import statistics

from src.data.load_hebrew import verses

POETIC = {"Job", "Ps", "Prov"}
ETNAHTA, MUNAH, MAHAPAKH, AZLA = "\u0591", "\u05A3", "\u05A4", "\u05A8"
JOIN = 0  # strength 0: joins to the next word. 1 cuts hardest, 4 least
# code point, name in prose, strength in prose, name in poetry, strength in poetry
MARKS = [
    (0x0591, "etnahta", 1, "etnahta", 2), (0x0592, "segol", 2, "segol", 3), (0x0593, "shalshelet", 2, "great shalshelet", 3),
    (0x0594, "little zaqef", 2, "zaqef", 3), (0x0595, "great zaqef", 2, "zaqef", 3), (0x0596, "tipeha", 2, "tarha", JOIN),
    (0x0597, "revia", 3, "revia", 3), (0x0598, "tsinnorit", JOIN, "tsinnorit", JOIN), (0x0599, "pashta", 3, "pashta", 4),
    (0x059A, "yetiv", 3, "yetiv", 4), (0x059B, "tevir", 3, "tevir", 4), (0x059C, "geresh", 4, "geresh", 4),
    (0x059D, "early geresh", 4, "revia mugrash", 3), (0x059E, "double geresh", 4, "double geresh", 4), (0x059F, "horns of a cow", 4, "horns of a cow", 4),
    (0x05A0, "great telisha", 4, "great telisha", 4), (0x05A1, "pazer", 4, "pazer", 4), (0x05A2, "upside-down etnahta", JOIN, "upside-down etnahta", JOIN),
    (0x05A3, "munah", JOIN, "munah", JOIN), (0x05A4, "mahapakh", JOIN, "mahapakh", JOIN), (0x05A5, "merkha", JOIN, "merkha", JOIN),
    (0x05A6, "double merkha", JOIN, "double merkha", JOIN), (0x05A7, "darga", JOIN, "darga", JOIN), (0x05A8, "azla", JOIN, "azla", JOIN),
    (0x05A9, "little telisha", JOIN, "little telisha", JOIN), (0x05AA, "moon", JOIN, "moon", JOIN), (0x05AB, "ole", JOIN, "ole", 1),
    (0x05AC, "illuy", JOIN, "illuy", JOIN), (0x05AD, "dehi", 4, "dehi", 4), (0x05AE, "zarqa", 3, "tsinnor", 3),
    (0x05AF, "circle of the margin notes", JOIN, "circle of the margin notes", JOIN)]
TABLE = {chr(code): ((name, strength), (poetic, poetic_strength)) for code, name, strength, poetic, poetic_strength in MARKS}


def poetic(ref):
    """Job's opening and closing stories are told in prose and marked as prose."""
    book, chapter, verse = ref.split(".")
    if book == "Job":
        return (3, 2) <= (int(chapter), int(verse)) <= (42, 6)
    return book in POETIC


def strength(word, verse_song=False):
    """(strength, mark) of the hardest cut after a word, or (0, None). A joining mark with a bar after it cuts a little."""
    best = (9, None)
    for ch in word.text:
        if ch in TABLE:
            found = TABLE[ch][verse_song][1]
            if found and found < best[0]:
                best = (found, ch)
    if best[1] is None and "\u05C0" in word.after:
        bar = next((ch for ch in word.text if ch in (MUNAH, MAHAPAKH, AZLA)), None)
        return (4, bar) if bar else (0, None)
    return best if best[1] else (0, None)


def _cuts(words, song):
    """Strength after each word. In poetry the ole sits before the word that really ends the clause, under a merkha."""
    marks = [strength(word, song) for word in words]
    for i, word in enumerate(words[:-1]):
        if song and marks[i][1] == "\u05AB" and "\u05A5" not in word.text:
            j = next((k for k in range(i + 1, min(i + 3, len(words))) if "\u05A5" in words[k].text), None)
            if j is not None:
                marks[i], marks[j] = (0, None), marks[i]
    return marks


def tree(ref, words):
    """A tree of twos over word positions: an int, or (left, right, mark). The last word's own mark belongs to the cut above it."""
    return split(_cuts(words, poetic(ref)))


def split(marks):
    """The same tree from [(strength, mark)], one for each word. Strength 0 joins."""
    def cut(start, end):
        if end - start == 1:
            return start + 1
        inner = [(marks[i][0], i) for i in range(start, end - 1) if marks[i][0]]
        if not inner:  # only joining marks: one phrase, cut before its last word
            return cut(start, end - 1), end, None
        at = min(inner)[1]  # the hardest, and the first of its kind
        return cut(start, at + 1), cut(at + 1, end), marks[at][1]

    return cut(0, len(marks)) if marks else None


def leaves(node):
    return [node] if isinstance(node, int) else [] if node is None else leaves(node[0]) + leaves(node[1])


def count_marks():
    """The book's table: how often the main rest stands once in a prose verse, where it falls, and every mark's count."""
    prose = [words for ref, words in verses() if ref.split(".")[0] not in POETIC]
    hits, bands, at = collections.Counter(), collections.defaultdict(lambda: [0, 0]), []
    for words in prose:
        found = [i for i, word in enumerate(words) if ETNAHTA in word.text]
        hits[len(found)] += 1
        band = bands["1-5" if len(words) < 6 else "6-9" if len(words) < 10 else "10+"]
        band[0] += 1
        band[1] += len(found) == 1
        if len(found) == 1:
            at.append((found[0] + 1) / len(words))
    signs = collections.Counter(ch for _, words in verses() for word in words for ch in word.text if "\u0591" <= ch <= "\u05AE")
    return {"prose_verses": len(prose), "one_atnah": hits[1], "percent": round(100 * hits[1] / len(prose), 1),
            "bands": {k: [n, round(100 * h / n, 1)] for k, (n, h) in bands.items()}, "mean_split": round(statistics.mean(at), 3),
            "signs": {f"U+{ord(ch):04X}": n for ch, n in signs.most_common()}}
