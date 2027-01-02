"""The square of all verse pairs, cut in pieces of 256 by 256. A dot is one pair: x is the earlier verse and y the later, both in Bible order."""

import collections
import json

SIDE = 256
LANGUAGES, PLANES = ("original", "greek", "latin", "english"), ("word", "verse", "passage")
TONGUES = {"H": 0, "G": 1, "latin": 2, "english": 3}
Dot = collections.namedtuple("Dot", "x y bits language plane listed")


def levels(verses):
    """How many pieces a side at each level, from the deepest out to one piece."""
    out = [-(-verses // SIDE)]
    while out[-1] > 1:
        out.append(-(-out[-1] // 2))
    return out


def possible(verses):
    """How many pieces each level could have: only half the square is used, and the diagonal."""
    return [n * (n + 1) // 2 for n in levels(verses)]


def strongest(dots):
    """One dot for each place, the strongest; ties go to the one that comes first in every order."""
    best = {}
    for dot in dots:
        here = best.get((dot.x, dot.y))
        if here is None or dot[2:] > here[2:]:
            best[dot.x, dot.y] = dot
    return best.values()


def pyramid(dots, verses):
    """[{(tile x, tile y): [Dot]}] for each level, deepest first. A level out, each dot is the largest of the four it covers, never their mean."""
    out, now = [], list(strongest(dots))
    for _ in levels(verses):
        cut = collections.defaultdict(list)
        for dot in now:
            cut[dot.x // SIDE, dot.y // SIDE].append(dot)
        out.append({tile: sorted(held) for tile, held in sorted(cut.items())})
        now = list(strongest(dot._replace(x=dot.x // 2, y=dot.y // 2) for dot in now))
    return out


def write(folder, name, dots, verses):
    """Two files: name.bin has six bytes for each dot (x and y in the tile, bits, language, plane, listed) and name.json says where each tile stands in it.

    A tile with nothing in it is in neither. Returns how many tiles and dots each level has.
    """
    body, index = bytearray(), []
    for level in pyramid(dots, verses):
        rows = []
        for (tx, ty), held in level.items():
            rows.append([tx, ty, len(body) // 6, len(held)])
            for dot in held:
                body += bytes((dot.x % SIDE, dot.y % SIDE, min(255, round(dot.bits)), dot.language, dot.plane, dot.listed))
        index.append(rows)
    (folder / f"{name}.bin").write_bytes(body)
    (folder / f"{name}.json").write_text(json.dumps({"verses": verses, "side": SIDE, "levels": index}, separators=(",", ":")), encoding="utf-8")
    return [{"tiles": len(rows), "dots": sum(r[3] for r in rows)} for rows in index]


def read(folder, name, level, tx, ty):
    """The dots of one tile, or an empty list when it holds nothing."""
    index = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
    for x, y, start, count in index["levels"][level]:
        if (x, y) == (tx, ty):
            with open(folder / f"{name}.bin", "rb") as handle:
                handle.seek(start * 6)
                body = handle.read(count * 6)
            return [Dot(tx * SIDE + body[i], ty * SIDE + body[i + 1], *body[i + 2:i + 6]) for i in range(0, len(body), 6)]
    return []


def chart(side, found, tongue, ask):
    """Dots for pairs of one language map: found is (index, index, bits) within side, whose refs are every verse of the Bible in order."""
    return (Dot(min(a, b), max(a, b), bits, TONGUES[tongue], PLANES.index("verse"), int(ask(side.refs[a], side.refs[b]))) for a, b, bits in found)
