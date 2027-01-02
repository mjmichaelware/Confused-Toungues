"""The Librarian fetches the facts, from the book on this phone and from nowhere else. It never guesses a number."""

from src.agent.tools import call

WORDS, LINKS = 5, 3  # more would bury the point


def gather(db, mine, read):
    """The packet for what the Reader understood: the checked answer when there is one, or the verses and words themselves. None when nothing was found."""
    if read["kind"] == "claim":
        body = call(mine, db, "claim", number=read["claims"][0]["number"])
    elif read["verses"] or read["words"]:
        words = [f"{w['language']}{w['number']}" for w in read["words"][:1]]
        shown = None if read["verses"] else call(mine, db, "example", code=words[0])
        verses = read["verses"][:3] or [shown["verse"]] * bool(shown)
        body = call(mine, db, "gather", text=read["read"], verses=verses, words=words, how="named" if read["kind"] in ("verse", "word") else "nearest wording")
    else:
        return None
    return body | {"asked": read["asked"], "words": body["words"][:WORDS], "links": body["links"][:LINKS]}

