"""Every count comes from one list: one row for each number, verse, word and piece."""

import collections
import functools

from src.data.clean import reading
from src.data.load_hebrew import split_word, verses
from src.data.load_lexicon import entries
from src.data.names import names

Use = collections.namedtuple("Use", "verse position part text tag language")


@functools.cache
def uses():
    """number -> [Use]"""
    out = collections.defaultdict(list)
    for ref, words in verses():
        for position, word in enumerate(words, 1):
            for part, piece in enumerate(split_word(word), 1):
                if piece.number:
                    out[piece.number].append(Use(ref, position, part, reading(piece.text), piece.tag, piece.language))
    return dict(out)


@functools.cache
def ranked():
    """Numbers of every Hebrew word that is not a name, commonest first; ties go to the lower number."""
    def name(number):
        return number in names() or sum(use.tag[:2] == "Np" for use in uses()[number]) * 2 > len(uses()[number])

    plain = [n for n in uses() if n in entries() and entries()[n]["language"] != "arc" and not name(n)]
    return sorted(plain, key=lambda n: (-len(uses()[n]), n))


@functools.cache
def contents():
    """For each verse, the numbers of its nouns, verbs and adjectives in order."""
    return [[p.number for w in words for p in split_word(w) if p.number and p.tag[:1] in "NVA"] for _, words in verses()]


def coverage(steps=(50, 100, 200, 300, 500, 750, 1000, 1500, 2000, 3000)):
    """What share of running words, and of whole verses, the commonest words open."""
    tokens = collections.Counter(n for verse in contents() for n in verse)
    order = [n for n, _ in tokens.most_common() if n not in names()]
    plain, running, known, table = sum(tokens[n] for n in order), 0, set(names()), {}
    for index, number in enumerate(order, 1):
        running += tokens[number]
        known.add(number)
        if index in steps:
            whole = sum(known.issuperset(verse) for verse in contents())
            table[index] = {"words": round(100 * running / plain, 1), "verses": round(100 * whole / len(contents()), 1)}
    return {"total": tokens.total(), "names": len(names()), "plain_lemmas": len(order), "table": table}
