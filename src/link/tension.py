"""Where two verses stand on shared ground and hold opposite poles, people see a contradiction. This finds such pairs; it does not say who is right."""

import collections

from src.link.marker import bits, marks
from src.link.score import bits as worth
from src.link.sets import COMMON, hebrew

LEAST_WORDS, LEAST_BITS = 2, 24.0  # the floor of a bridge step


def compare(a, b):
    """(axes where one verse holds only A and the other only B, axes both touch), from two verses' bits"""
    both = a.keys() & b.keys()
    return sorted(x for x in both if {a[x], b[x]} == {1, 2}), sorted(both)


def tensions(db, on):
    """[(opposed axes, shared axes, bits, verse, verse)]: most opposition first, then widest shared ground. on names the axes in use.

    Words up to the bridge's limit count as ground, since a seeming contradiction is often made of plain words.
    """
    side, poles = hebrew(db), collections.defaultdict(lambda: (set(), set()))
    held = bits(m for m in marks(db) if m.axis in on)
    for verse, axes in held.items():
        for axis, bit in axes.items():
            if bit < 3:
                poles[axis][bit - 1].add(side.place[verse])
    ground = collections.defaultdict(lambda: [0, 0.0])
    for places in side.postings().values():
        if 2 <= len(places) <= COMMON:
            value, facing = worth(len(places), len(side.refs)), set()
            for first, second in poles.values():
                theirs = [p for p in places if p in second]
                facing.update((min(a, b), max(a, b)) for a in places if a in first for b in theirs)
            for pair in facing:
                ground[pair][0] += 1
                ground[pair][1] += value
    out = []
    for (a, b), (words, total) in ground.items():
        if words >= LEAST_WORDS and total >= LEAST_BITS:
            a, b = side.refs[a], side.refs[b]
            against, both = compare(held[a], held[b])
            out.append((against, both, round(total, 1), a, b))
    return sorted(out, key=lambda t: (-len(t[0]), -t[2], t[3], t[4]))
