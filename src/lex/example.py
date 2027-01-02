"""The verse to meet a word in: the one whose other words you are likeliest to know already."""


def example(words, n):
    """4 to 14 written words, no rare neighbors, few names; None when there is no such verse."""
    best = None
    for verse in dict.fromkeys(u.verse for u in words.uses[n]):
        size = words.length[verse]
        if 4 <= size <= 14:
            numbers = words.numbers[verse]
            hardest = max([words.rank[x] for x in numbers if x != n and x in words.rank] or [1])
            strange = sum(x not in words.rank for x in numbers)
            key = (hardest + 150 * strange + 8 * size, verse)
            best = min(best or key, key)
    return best and best[1]


def needs(words, n, verse):
    """(commoner words in the verse, rarer ones). Only the first are needed: links always run to a lower rank, so there is no loop."""
    numbers = {x for x in words.numbers[verse] if x in words.rank}
    return (sorted((x for x in numbers if words.rank[x] < words.rank[n]), key=words.rank.get),
            sorted((x for x in numbers if words.rank[x] > words.rank[n]), key=words.rank.get))
