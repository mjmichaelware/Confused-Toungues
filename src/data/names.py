"""A lemma is a name when more than half its uses are tagged as one."""

from src.data.load_hebrew import split_word


def name_counts(verses):
    """lemma -> (name-tagged uses, all uses)."""
    found = {}
    for _, words in verses:
        for word in words:
            pieces, _ = split_word(word)
            for piece in pieces:
                if not piece["lemma"]:
                    continue
                name_uses, all_uses = found.get(piece["lemma"], (0, 0))
                all_uses += 1
                if piece["tag"].startswith("Np"):
                    name_uses += 1
                found[piece["lemma"]] = (name_uses, all_uses)
    return found


def names(verses):
    return sorted(number for number, (name_uses, all_uses) in name_counts(verses).items() if name_uses * 2 > all_uses)
