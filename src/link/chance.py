"""The ground that links stand on: the same verses with their words dealt again, many times."""

import functools
import json
import random

from src.data.fetch import home
from src.link.score import pairs
from src.link.sets import RARE, Verses

RUNS = 20
SHARED, BITS = (1, 2, 3, 4), (20, 30, 40, 50, 60)


def deal(side, seed):
    """Words dealt again inside each book. Every verse keeps its size and every word its count, and no verse gets a word twice."""
    rng, out = random.Random(seed), [None] * len(side.refs)
    for start, end in side.books():
        where = [i for i in range(start, end) for _ in side.sets[i]]
        pool = [word for i in range(start, end) for word in sorted(side.sets[i])]
        rng.shuffle(pool)
        held = {i: {} for i in range(start, end)}
        for i, word in zip(where, pool):
            held[i][word] = held[i].get(word, 0) + 1
        for spot, i in enumerate(where):  # a word that came twice changes places with one from another verse, where neither is a repeat
            while held[i][pool[spot]] > 1:
                other = rng.randrange(len(pool))
                j, mine, theirs = where[other], pool[spot], pool[other]
                if theirs not in held[i] and mine not in held[j]:
                    pool[spot], pool[other] = theirs, mine
                    held[i][mine] -= 1
                    held[i][theirs] = held[j][mine] = 1
                    held[j][theirs] -= 1
                    if not held[j][theirs]:
                        del held[j][theirs]
        for i in range(start, end):
            out[i] = frozenset(held[i])
    return Verses(side.refs, out)


def tally(side):
    """How many pairs share at least 1, 2, 3, 4 telling words, and how many reach each number of bits."""
    shared, worth = [0] * len(SHARED), [0] * len(BITS)
    for _, _, count, total in pairs(side):
        for k in range(min(count, len(SHARED))):
            shared[k] += 1
        for k, cut in enumerate(BITS):
            if total < cut:
                break
            worth[k] += 1
    return shared + worth


def spread(rows):
    """[[lowest, mean, highest]] of each column"""
    return [[min(c), round(sum(c) / len(c), 1), max(c)] for c in zip(*rows)]


def table(side, runs=RUNS):
    """The whole table: what is in the text, and the lowest, mean and highest that luck gives. One shuffle at a time is held in memory."""
    return {"columns": [f"share>={k}" for k in SHARED] + [f"bits>={c}" for c in BITS], "real": tally(side), "shuffled": spread([tally(deal(side, seed)) for seed in range(runs)]), "runs": runs}


def lists(side, rare=RARE, runs=3):
    """([bits of each link], [the same after each shuffle]) for pairs that share two telling words or more"""
    def every(one):
        return [total for _, _, shared, total in pairs(one, rare) if shared >= 2]
    return every(side), [every(deal(side, seed)) for seed in range(runs)]


def lines(found, cuts):
    """{bits: {real, shuffled, runs}}: the shorter table, for a map or a smaller text"""
    real, fakes = found
    return {str(cut): {"real": sum(b >= cut for b in real), "shuffled": round(sum(b >= cut for f in fakes for b in f) / len(fakes), 1), "runs": len(fakes)} for cut in cuts}


def falls(real, kinds):
    """{real, luck}: how many links stand at each whole number of bits or above, from 0 up, and how many luck makes. A map holds several kinds of link; kinds has the shuffles of each."""
    def down(found, share):
        out, total = [0.0] * 256, 0.0
        for b in found:
            out[min(255, round(b))] += share
        for k in range(255, -1, -1):
            total = out[k] = total + out[k]
        return out
    luck = [down([b for f in fakes for b in f], 1 / len(fakes)) for fakes in kinds]
    top = min(255, round(max(real)))
    return {"real": [round(n) for n in down(real, 1)][:top + 1], "luck": [round(sum(n), 1) for n in zip(*luck)][:top + 1]}


def label(table, bits):
    """The odds of the list a link belongs to: everything in its table at least as strong as the highest line it clears. table is {bits: {real, shuffled}}."""
    line = max((cut for cut in map(float, table) if cut <= bits), default=min(map(float, table)))
    row = table[f"{line:g}"]
    return odds(row["real"], row["shuffled"], row.get("runs", RUNS))


def odds(real, shuffled, runs=RUNS):
    """How many links of a list luck would make, in words a person can use. None in twenty runs is not never."""
    if not real:
        return "There are no links at this height."
    if not shuffled:
        return f"Luck made none in {runs} tries, so it explains fewer than one in {max(2, real * runs):,} of these."
    share = real / shuffled
    return f"About one in {share:,.0f} of these is luck." if share >= 1.5 else "Luck alone would make about as many."


@functools.lru_cache(maxsize=2)
def _read(path, _):
    return json.loads(path.read_text(encoding="utf-8"))


def numbers():
    """The numbers of the last run, for a page to print beside its lists. Empty before the first run; read again only when the file is a new one."""
    path = home() / "links" / "numbers.json"
    return _read(path, path.stat().st_mtime_ns) if path.exists() else {}
