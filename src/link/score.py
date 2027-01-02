"""How surprising is it that two verses hold these words together? Rare words say more, and only pairs that share one are ever looked at."""

import array
import math

from src.link.sets import RARE

SHIFT = 64  # a word's verse count is kept beside the pair it joins; RARE is below this


def bits(count, verses):
    """The surprise of finding a word of this verse count in both of two given verses."""
    return 2 * math.log2(verses / count)


def pairs(side, rare=RARE):
    """Yield (first index, second index, shared words, bits) for every pair that shares a telling word. Memory holds one number for each word two verses share."""
    size, keys, worth = len(side.refs), array.array("q"), [0.0] * (rare + 1)
    for count in range(2, rare + 1):
        worth[count] = bits(count, size)
    for places in side.postings().values():
        count = len(places)
        if 2 <= count <= rare:
            for i, a in enumerate(places):
                keys.extend([(a * size + b) * SHIFT + count for b in places[i + 1:]])
    last, shared, total = -1, 0, 0.0
    for key in sorted(keys):
        pair, count = divmod(key, SHIFT)
        if pair != last:
            if shared:
                yield *divmod(last, size), shared, total
            last, shared, total = pair, 0, 0.0
        shared += 1
        total += worth[count]
    if shared:
        yield *divmod(last, size), shared, total


def telling(side, rare=RARE):
    """Words that can carry a link: in two verses or more, and in no more than the limit."""
    return {word for word, places in side.postings().items() if 2 <= len(places) <= rare}
