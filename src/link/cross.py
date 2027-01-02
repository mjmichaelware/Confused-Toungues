"""Links from the Hebrew Bible to the New Testament. Greek is the only ground the two share: the Greek word behind each Hebrew one, and the Greek the apostles wrote."""

import array
import collections
import math

from src.link.chance import deal

MOST_OLD, MOST_NEW = 300, 150  # a word in more verses than this on its side says little and would fill the memory
CUTS, RUNS = (35, 40, 45, 50, 60, 70), 3
LOW = 2  # shared words a link needs


def worth(old, new):
    """Greek number -> (its verses in the Hebrew Bible, its verses in the New Testament, its bits). Each side weighs a word by how rare it is there."""
    a, b = old.postings(), new.postings()
    full_old, full_new = sum(map(bool, old.sets)), sum(map(bool, new.sets))
    return {w: (a[w], b[w], math.log2(full_old / len(a[w])) + math.log2(full_new / len(b[w]))) for w in a.keys() & b.keys() if len(a[w]) <= MOST_OLD and len(b[w]) <= MOST_NEW}


def pairs(old, new):
    """Yield (old index, new index, shared words, bits) for pairs that share two or more. One New Testament verse at a time, so little is held at once."""
    by_word = worth(old, new)
    total, shared = array.array("d", bytes(8 * len(old.refs))), array.array("H", bytes(2 * len(old.refs)))
    for j, words in enumerate(new.sets):
        touched = []
        for word in words:
            if word in by_word:
                places, _, value = by_word[word]
                for i in places:
                    if not shared[i]:
                        touched.append(i)
                    shared[i] += 1
                    total[i] += value
        for i in touched:
            if shared[i] >= LOW:
                yield i, j, shared[i], total[i]
            shared[i], total[i] = 0, 0.0


def tally(old, new):
    count = [0] * len(CUTS)
    for _, _, _, total in pairs(old, new):
        for k, cut in enumerate(CUTS):
            if total < cut:
                break
            count[k] += 1
    return count


def table(old, new, runs=RUNS):
    """{bits: {real, shuffled, runs}}: links, and the mean after the Greek words of each New Testament book are dealt again. The old side is left alone,
    so that the style of its books does not hide anything."""
    real, fake = tally(old, new), [tally(old, deal(new, seed)) for seed in range(runs)]
    return {str(cut): {"real": real[k], "shuffled": round(sum(f[k] for f in fake) / runs, 1), "runs": runs} for k, cut in enumerate(CUTS)}


def by_book(found, new, cut=45):
    """New Testament book -> [links at or above this many bits, percent of its verses they reach]"""
    size, links, reached = collections.Counter(r.split(".")[0] for r, words in zip(new.refs, new.sets) if words), collections.Counter(), collections.defaultdict(set)
    for _, j, _, total in found:
        if total >= cut:
            book = new.refs[j].split(".")[0]
            links[book] += 1
            reached[book].add(j)
    return {book: [links[book], round(100 * len(reached[book]) / size[book], 1)] for book in sorted(links, key=lambda b: -links[b])}
