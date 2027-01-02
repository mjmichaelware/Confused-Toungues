"""A word is a name when more than half its uses as a noun, verb or adjective are tagged as one."""

import functools

from src.data.load_hebrew import split_word, verses


@functools.cache
def names():
    """Numbers of every name. Some words are both, such as Adam."""
    found, every = {}, {}
    for _, words in verses():
        for word in words:
            for piece in split_word(word):
                if piece.number and piece.tag[:1] in "NVA":
                    every[piece.number] = every.get(piece.number, 0) + 1
                    found[piece.number] = found.get(piece.number, 0) + (piece.tag[:2] == "Np")
    return frozenset(n for n in every if found[n] * 2 > every[n])
