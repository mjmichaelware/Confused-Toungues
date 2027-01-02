"""Two Hebrew words that one Greek word mostly stands for sat close to each other for the people who translated them. Reported apart, and never added to the main score."""

import collections
import math

from src.data.load_greek import NUMERALS, SMALL
from src.link.sets import RARE

MAIN, LEAST, QUARTER = .4, 3, .25  # share of a word's places that its main partner needs, and how often at least


def partners(db):
    """Hebrew word -> its one main Greek partner, where it has one that is neither a small word nor a number."""
    seen, out = collections.defaultdict(collections.Counter), {}
    for word, greek in db.execute("SELECT lemma, greek_lemma FROM piece WHERE lemma > 0 AND greek_lemma IS NOT NULL"):
        seen[word][greek] += 1
    for word, found in seen.items():
        greek, times = min(found.items(), key=lambda x: (-x[1], x[0]))
        if times >= LEAST and times >= MAIN * found.total() and str(greek) not in SMALL | NUMERALS:
            out[word] = greek
    return out


def _twins(side, main):
    """[(word, word, Greek word, their places, a quarter of their bits)] for different Hebrew words with one main partner"""
    groups, size = collections.defaultdict(list), len(side.refs)
    for word, places in side.postings().items():
        if word in main and len(places) <= RARE:
            groups[main[word]].append((word, places))
    for greek, words in groups.items():
        words.sort()
        for i, (x, a) in enumerate(words):
            for y, b in words[i + 1:]:
                yield x, y, greek, a, b, QUARTER * (math.log2(size / len(a)) + math.log2(size / len(b)))


def count(side, main, least=2):
    """How many verse pairs are joined by this many pairs of near words or more."""
    found = collections.Counter()
    for _, _, _, a, b, _ in _twins(side, main):
        found.update((min(p, q), max(p, q)) for p in a for q in b if p != q)
    return sum(k >= least for k in found.values())


def between(side, main, a, b):
    """{bits, words: [[Hebrew, Hebrew, Greek]]}: the near words of two verses, each word used once. Kept out of every other score."""
    i, j = side.place[a], side.place[b]
    left, right, out = sorted(side.sets[i] - side.sets[j]), sorted(side.sets[j] - side.sets[i]), []
    count_of, total = side.counts(), 0.0
    for x in left:
        y = next((y for y in right if main.get(x) is not None and main.get(x) == main.get(y)), None)
        if y is not None and count_of[x] <= RARE and count_of[y] <= RARE:
            right.remove(y)
            out.append([x, y, main[x]])
            total += QUARTER * (math.log2(len(side.refs) / count_of[x]) + math.log2(len(side.refs) / count_of[y]))
    return {"bits": round(total, 1), "words": out}
