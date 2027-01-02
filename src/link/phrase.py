"""Common words in a rare order are proof too. And cousins: words that grow from one root, which count half, and only if they beat luck."""

import collections
import math
import random

from src.data.load_greek import NUMERALS, SMALL
from src.link.score import bits, pairs
from src.link.sets import RARE, Verses, one_number

SHORT, LONG = 3, 7  # words in a run
ALONE = 10  # bits: a run counts only if its words would fall together by luck less than once in a thousand books of this size
FLOOR, MOST = 24.0, 5  # across the Testaments a run needs these bits; inside one it may stand in this many verses, which comes to the same
ROOT_SHARE = .1  # roots are used only if luck explains no more than one in ten of the links they bring


def texts(db):
    """{H, old, new}: verse -> its words in order. Hebrew keeps every word; Greek leaves out the smallest and the number words, as its sets do."""
    skip, one, out = SMALL | NUMERALS, one_number(db), {"H": {}, "old": {}, "new": {}}
    for kind, query in (("H", "SELECT w.verse, w.lemma FROM word w JOIN verse v ON v.id = w.verse WHERE v.plane = 'hebrew' AND w.lemma IS NOT NULL ORDER BY v.place, w.position"),
                        ("old", "SELECT p.verse, p.greek_lemma FROM piece p JOIN verse v ON v.id = p.verse WHERE p.greek_lemma IS NOT NULL ORDER BY v.place, p.part"),
                        ("new", "SELECT u.verse, u.lemma FROM use u JOIN verse v ON v.id = u.verse WHERE u.language = 'G' ORDER BY v.place, u.position")):
        for verse, word in db.execute(query):
            word = one.get(word, word) if kind == "new" else word
            if kind == "H" or str(word) not in skip:
                out[kind].setdefault(verse, []).append(word)
    return out


def shuffled(text, seed):
    """The same words in every verse, in another order."""
    rng = random.Random(seed)
    return {verse: rng.sample(words, len(words)) for verse, words in text.items()}


def _rarity(*sides):
    count = collections.Counter(word for side in sides for words in side.values() for word in words)
    total = count.total()
    return {word: math.log2(total / k) for word, k in count.items()}, math.log2(total)


def _runs(text, rarity, size):
    """run -> the verses that hold it, for runs that luck would hardly make"""
    out = collections.defaultdict(set)
    for verse, words in text.items():
        values = [rarity[w] for w in words]
        for start in range(len(words) - SHORT + 1):
            total = sum(values[start:start + SHORT - 1])
            for end in range(start + SHORT, min(start + LONG, len(words)) + 1):
                total += values[end - 1]
                if total - size >= ALONE:
                    out[tuple(words[start:end])].add(verse)
    return out


def phrases(first, second=None):
    """{(verse, verse): (bits, run)}: the longest proof for each pair. One text gives pairs inside it; two give pairs across."""
    rarity, size = _rarity(first, *([second] if second else []))
    left, best = _runs(first, rarity, size), {}
    right = _runs(second, rarity, size) if second else left
    for run in left.keys() & right.keys():
        a, b = left[run], right[run]
        value = math.log2(len(first) / len(a)) + math.log2(len(second or first) / len(b))
        if value < FLOOR if second else not 2 <= len(a) <= MOST:
            continue
        for p in a:
            for q in b:
                if second or p < q:
                    old = best.get((p, q))
                    if old is None or (len(run), value, run) > (len(old[1]), old[0], old[1]):
                        best[p, q] = (value, run)
    return best


def roots(db, side):
    """What roots would add: pairs that reach two proofs only by a shared root, at half bits. Returns how many."""
    root = {r[0]: r[1] for r in db.execute("SELECT number, coalesce(root, number) FROM lemma WHERE language = 'H'")}
    rooted = Verses(side.refs, [frozenset(root.get(w, w) for w in words) for words in side.sets])
    proofs, value = collections.Counter(), collections.defaultdict(float)
    for a, b, shared, total in pairs(side):
        proofs[a, b], value[a, b] = (shared, total) if shared < 2 else (-10 ** 6, 0.0)
    for word, places in rooted.postings().items():
        if 2 <= len(places) <= RARE:
            for i, a in enumerate(places):
                for b in places[i + 1:]:
                    if not any(root.get(w, w) == word for w in side.sets[a] & side.sets[b]):
                        proofs[a, b] += 1
                        value[a, b] += bits(len(places), len(side.refs)) / 2
    return sum(k >= 2 and value[pair] >= FLOOR for pair, k in proofs.items())


def root_scorer(real, by_luck):
    """Whether roots may be used at all."""
    return {"real": real, "shuffled": by_luck, "on": by_luck <= ROOT_SHARE * real}
