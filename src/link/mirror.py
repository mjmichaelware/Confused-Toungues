"""Words that come back turned around, and words that come back in step. Counted in verses and then in whole chapters, and always beside what luck makes."""

import collections
import math
import random

from src.link.sets import COMMON

DEEP, RUNS = 3, 20
ORDERS, RARELY = 200, .01  # other orders tried for each chapter, and how rarely luck may do as well before anything is said
LEAST = 8  # verses a chapter needs


def runs_of(db):
    """[(verse, [nouns, verbs and adjectives in order, names left out])]"""
    out = collections.OrderedDict((r[0], []) for r in db.execute("SELECT id FROM verse WHERE plane != 'greek' ORDER BY place"))
    for verse, word in db.execute("SELECT u.verse, u.lemma FROM use u JOIN verse v ON v.id = u.verse JOIN lemma l ON l.language = 'H' AND l.number = u.lemma "
                                  "WHERE u.language = 'H' AND substr(u.tag, 1, 1) IN ('N', 'V', 'A') AND l.name = 0 ORDER BY v.place, u.position, u.part"):
        out[verse].append(word)
    return list(out.items())


def _twice(words):
    """[(place, later place, word)]: every way to pair two places of one word"""
    at = collections.defaultdict(list)
    for i, word in enumerate(words):
        at[word].append(i)
    return sorted((p, q, word) for word, places in at.items() for k, p in enumerate(places) for q in places[k + 1:])


def chain(words, mirrored=True):
    """[(place, later place, word)] for the longest run of different words that comes back in reverse, or in the same order. Every pairing is tried, since a word used three times has several."""
    twice, best = _twice(words), []

    def grow(chain, used, start):
        nonlocal best
        if len(chain) > len(best):
            best = chain
        for k in range(start, len(twice)):
            p, q, word = twice[k]
            if word not in used and (not chain or chain[-1][0] < p and (q < chain[-1][1] if mirrored else chain[-1][1] < q and p < chain[0][1])):
                grow(chain + [twice[k]], used | {word}, k + 1)

    grow([], frozenset(), 0)
    return best


def returns(words, mirrored=True):
    """The same run as words alone"""
    return [word for *_, word in chain(words, mirrored)]


def tally(runs, seed=None):
    """(verses with a mirror three deep, verses where three words return in step). With a seed the words of each verse are first shuffled."""
    rng, mirrors, steps = random.Random(seed), 0, 0
    for _, words in runs:
        if seed is not None:
            words = rng.sample(words, len(words))
        if len(words) - len(set(words)) >= DEEP:
            mirrors += len(returns(words)) >= DEEP
            steps += len(returns(words, False)) >= DEEP
    return mirrors, steps


def table(runs, tries=RUNS):
    """{deep_mirrors, same_order}: each with what the text has and the mean after shuffling the words inside each verse"""
    real, fake = tally(runs), [tally(runs, seed) for seed in range(tries)]
    return {name: {"real": real[i], "shuffled": round(sum(f[i] for f in fake) / tries)} for i, name in enumerate(("deep_mirrors", "same_order"))}


def _pairs(sets, value):
    """What each two verses of a chapter share, in bits"""
    return {(i, j): sum(value[w] for w in sets[i] & sets[j]) for i in range(len(sets)) for j in range(i + 1, len(sets)) if sets[i] & sets[j]}


def _folded(shared, order):
    """The bits that meet when this order of verses is folded in the middle: first on last, second on last but one"""
    size, at = len(order), {verse: place for place, verse in enumerate(order)}
    return sum(bits for (i, j), bits in shared.items() if at[i] + at[j] == size - 1)


def chapters(side, orders=ORDERS):
    """{tested, by_luck, found: [(chapter, bits, [low, mean, high], share)]}. Whole verses are put in other orders, since words in one chapter cluster by topic.

    Only chapters that beat all but one in a hundred of those orders are named, beside how many would do so by luck.
    """
    value = {w: 2 * math.log2(len(side.refs) / k) for w, k in side.counts().items() if 2 <= k <= COMMON}
    parts, found = collections.OrderedDict(), []
    for ref, words in zip(side.refs, side.sets):
        parts.setdefault(ref.rsplit(".", 1)[0], []).append(words & value.keys())
    tested = 0
    for name, sets in parts.items():
        if len(sets) < LEAST:
            continue
        tested += 1
        shared, rng = _pairs(sets, value), random.Random(name)
        real = _folded(shared, range(len(sets)))
        others = [_folded(shared, rng.sample(range(len(sets)), len(sets))) for _ in range(orders)] if real else []
        as_good = (1 + sum(o >= real for o in others)) / (1 + orders)
        if real and as_good <= RARELY:
            found.append((name, round(real, 1), [round(min(others), 1), round(sum(others) / orders, 1), round(max(others), 1)], round(as_good, 4)))
    return {"tested": tested, "by_luck": round(tested * RARELY, 1), "found": sorted(found, key=lambda f: (f[3], -f[1]))}
