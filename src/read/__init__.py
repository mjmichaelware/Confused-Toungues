"""One door to the reading pages. Each page has one address, and each address one record behind it.

/?verse=Gen.22           the chapter, to read        data/chapter/Gen.22.json
/?verse=Gen.22.1         one verse and what stands beside it    data/verse/Gen.22.1.json
/?chapter=Gen.22         what to know before you read it        data/about/Gen.22.json
/?uses=H1254&by=doer&from=0    every use of a word               data/uses/H1254.doer.0.json
"""

import re

from src.read import chapter, names_card, places_card, use_list, verse

WORD, CHAPTER = re.compile(r"([HG])(\d{1,5})"), re.compile(r"(\w{2,7})\.(\d{1,3})")


def _chapter(db, name):
    found = CHAPTER.fullmatch(name)
    return found and chapter.chapter(db, found[1], int(found[2]))


def _about(db, name):
    found = CHAPTER.fullmatch(name)
    return found and chapter.about(db, found[1], int(found[2]))


def _uses(db, name):
    code, _, rest = name.partition(".")
    order, _, start = rest.partition(".")
    return use_list.page(db, code, order, int(start)) if WORD.fullmatch(code) and re.fullmatch(r"\d{1,5}", start) else None


def _card(db, name):
    """What one tap on a word shows beyond its own line: how often it is used, who it names, and where that was."""
    row = db.execute("SELECT form, sound, gloss, count FROM lemma WHERE language = ? AND number = ?", (name[0], int(name[1:]))).fetchone() if WORD.fullmatch(name) else None
    return row and {"word": name, **dict(row), "name": names_card.card(db, name), "places": places_card.card(db, name)}


# kind of record -> (how to make it, what to say when there is none)
RECORDS = {"chapter": (_chapter, "No chapter is called {}."), "about": (_about, "There is no page of facts for {}. They are made for the Hebrew chapters."), "verse": (verse.verse, "No verse is called {}."),
           "uses": (_uses, "There is no such list of uses."), "card": (_card, "No word has the number {}.")}
