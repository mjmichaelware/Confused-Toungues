"""A verse as the scrolls have it: letters only, with the full form one tap away."""

from src.data.clean import letters, reading

AFTER = 11  # the lesson that teaches reading without vowels


def words(db, ref):
    """[[letters only, with vowels, sound, gloss]]: the first is on the page, the rest wait under a tap."""
    return [[letters(r["text"]), reading(r["text"]), r["sound"], r["gloss"]] for r in db.execute("SELECT text, sound, gloss FROM word WHERE verse = ? ORDER BY position", (ref,))]


def offered(done):
    """It is offered after lesson 11. Before that it only discourages."""
    return AFTER in done
