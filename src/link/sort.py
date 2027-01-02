"""Two tellings of one thing and a faint echo are different kinds of link. The share of words in common tells them apart."""

TOLD, PHRASE = .6, .35  # share of the shorter verse's words
FEW = 3  # fewer shared words than this is never a second telling, however short the verse


def sort(a, b):
    """twice told, shared phrase or echo, from the word sets of two verses"""
    both = len(a & b)
    share = both / max(1, min(len(a), len(b)))
    return "twice told" if share >= TOLD and both >= FEW else "shared phrase" if share >= PHRASE else "echo"
