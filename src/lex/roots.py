"""The root an 1890 dictionary gives for a word. It is history and sometimes a guess, and it does not say what a word means in a verse."""

NOTE = "A root is history, not proof. What a word means is settled by where it is used."


def root(words, n):
    """{number, word, sound, gloss, note} or None."""
    found = words.lemma[n]["root"]
    if not found or found == n or found not in words.lemma:
        return None
    return {**words.tag(found), "note": NOTE}
