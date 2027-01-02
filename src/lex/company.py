"""The words a word is found beside, more often than chance would put them there."""

import collections
import math


def company(words, n, top=4, widest=1500):
    """[(number, verses shared)]. Score: verses shared, times the surprise of sharing that many. Very common words are left out: they keep company with everything."""
    here, every = words.holding[n], words.hebrew_verses
    shared = collections.Counter(x for verse in here for x in set(words.numbers[verse]) if x != n and x in words.rank and len(words.holding[x]) < widest)
    score = {x: k * math.log2(k * every / (len(here) * len(words.holding[x]))) for x, k in shared.items() if k >= 2}
    return [(x, shared[x]) for x in sorted(score, key=lambda x: (-score[x], x))[:top] if score[x] > 3]
