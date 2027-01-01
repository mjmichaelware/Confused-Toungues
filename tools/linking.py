"""Link score: how surprising is it that two verses share these words? Used by measure.py and entries.py."""
import functools, math, random
import numpy as np
from corpus import BOOKS, contents, parts, verses

RARE = 60  # a word found in more verses than this is too common to carry a link


@functools.cache
def names():
    """Lemma numbers written as proper names more often than not."""
    t, k = {}, {}
    for _, ws in verses():
        for w in ws:
            for n, m, _ in parts(w):
                if n and m[:1] in "NVA":
                    t[n] = t.get(n, 0) + 1
                    k[n] = k.get(n, 0) + (m[:2] == "Np")
    return {n for n in t if k[n] * 2 > t[n]}


@functools.cache
def sets(with_names=False):
    """Each verse as a set of lemma numbers. Aramaic verses are empty: their words are rare only because the book is Hebrew."""
    skip = set() if with_names else names()
    return [set() if aramaic(ws) else set(c) - skip for c, (_, ws) in zip(contents(), verses())]


def aramaic(ws):
    return sum(w.morph[:1] == "A" for w in ws) * 2 > len(ws)


def postings(ss):
    inv = {}
    for i, s in enumerate(ss):
        for x in s:
            inv.setdefault(x, []).append(i)
    return inv


def weight(df, n):
    """Bits: chance that two given verses both hold a word with this verse count."""
    return 2 * math.log2(n / df)


def score(ss, rare=RARE):
    """Return (pair keys, shared-word counts, scores). key = a * n + b with a < b."""
    n, keys, ws = len(ss), [], []
    for _, v in postings(ss).items():
        if 2 <= len(v) <= rare:
            v = np.array(sorted(v))
            i, j = np.triu_indices(len(v), 1)
            keys.append(v[i] * n + v[j])
            ws.append(np.full(len(i), weight(len(v), n)))
    keys, ws = np.concatenate(keys), np.concatenate(ws)
    u, inv, cnt = np.unique(keys, return_inverse=True, return_counts=True)
    return u, cnt, np.bincount(inv, ws)


def shuffle(ss, rng, within_book):
    """Same verse sizes, same word counts; words dealt again across the whole text or only inside each book."""
    books = [i.split(".")[0] for i, _ in verses()]
    groups = [[k for k, b in enumerate(books) if b == B] for B in BOOKS] if within_book else [list(range(len(ss)))]
    out = [None] * len(ss)
    for g in groups:
        pool = [x for i in g for x in sorted(ss[i])]
        rng.shuffle(pool)
        it = iter(pool)
        for i in g:
            out[i] = {next(it) for _ in ss[i]}
    return out


def trial(args):
    seed, within, with_names, cuts = args
    _, cnt, s = score(shuffle(sets(with_names), random.Random(seed), within))
    return [int((cnt >= k).sum()) for k in (1, 2, 3, 4)] + [int((s >= c).sum()) for c in cuts]
