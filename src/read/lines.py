"""Where a line may end: at the strongest mark first, and no finer than the page is narrow.

After each word stands the width, in letters, below which the line has to break there. A page that fits 30 letters
breaks wherever the number is above 30. Psalms, Proverbs and the body of Job always break at the main rest.
"""

from src.data.accents import leaves, poetic, split, tree
from src.data.clean import greek_letters, letters

ALWAYS = 999
GREEK = {".": 1, ";": 1, "·": 1, ",": 2}  # the stops of the printed Greek, which has no chant marks


class _Word:
    def __init__(self, row):
        self.text, self.after = row["text"], row["after"]


def rests(ref, rows, plane):
    """{rests: [width] for each word, half: the last word of the first half where the verse is a song}"""
    if plane == "greek":
        size = [len(greek_letters(r["text"])) for r in rows]
        node, song = split([next(((GREEK[ch], ch) for ch in r["after"] if ch in GREEK), (0, None)) for r in rows]), False
    else:
        size, node, song = [len(letters(r["text"])) for r in rows], tree(ref, [_Word(r) for r in rows]), poetic(ref)
    out = [0] * len(rows)

    def walk(part):
        if isinstance(part, int) or part is None or part[2] is None:  # one word, or one phrase, which stays whole
            return
        inside = leaves(part)
        out[leaves(part[0])[-1] - 1] = sum(size[i - 1] for i in inside) + len(inside) - 1
        walk(part[0])
        walk(part[1])
    walk(node)
    if song and not isinstance(node, int) and node[2] is not None:
        half = leaves(node[0])[-1]
        out[half - 1] = ALWAYS
        return {"rests": out, "half": half}
    return {"rests": out}


def cut(widths, room):
    """[[positions]], one list for each line of a page that fits this many letters."""
    lines = [[]]
    for at, width in enumerate(widths, 1):
        lines[-1].append(at)
        if width > room and at < len(widths):
            lines.append([])
    return lines
