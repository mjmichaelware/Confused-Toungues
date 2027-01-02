"""Each verse as a set of its telling words: nouns, verbs and adjectives, once each, with names left out.

Aramaic verses are empty. Their words are rare only because the rest of the book is Hebrew, and left in they made a quarter of the strongest links.
"""

import collections

from src.data.load_greek import NUMERALS, SMALL

RARE = 60  # a word in more verses than this is too common to carry a link
COMMON = 400  # a word in more verses than this proves nothing, even for a bridge
SKIP = ",".join(sorted(SMALL | NUMERALS))

# The three ways a verse holds a word. Every search adds its own AND: one verse, one word, or nothing for all of them.
HOLDS = {
    "H": "SELECT DISTINCT u.verse, u.lemma AS word FROM use u JOIN verse v ON v.id = u.verse JOIN lemma l ON l.language = 'H' AND l.number = u.lemma "
         "WHERE u.language = 'H' AND v.plane = 'hebrew' AND substr(u.tag, 1, 1) IN ('N', 'V', 'A') AND l.name = 0",
    "old": "SELECT DISTINCT u.verse, u.greek_lemma AS word FROM piece u JOIN verse v ON v.id = u.verse "
           f"WHERE u.greek_lemma IS NOT NULL AND u.tag NOT LIKE 'Np%' AND u.greek_lemma NOT IN ({SKIP})",
    "new": "SELECT DISTINCT u.verse, u.lemma AS word, l.form FROM use u JOIN lemma l ON l.language = 'G' AND l.number = u.lemma WHERE u.language = 'G'"}
COLUMN = {"H": "u.lemma", "old": "u.greek_lemma", "new": "u.lemma"}


class Verses:
    """The verses of one side. refs are in Bible order, sets hold word numbers, and an index is a place in refs."""

    def __init__(self, refs, sets):
        self.refs, self.sets, self.place = refs, sets, {r: i for i, r in enumerate(refs)}

    def books(self):
        """[(first index, one past the last)] of each book, in order"""
        out, start = [], 0
        for i in range(1, len(self.refs) + 1):
            if i == len(self.refs) or self.refs[i].split(".")[0] != self.refs[start].split(".")[0]:
                out.append((start, i))
                start = i
        return out

    def postings(self):
        """word -> the indexes of its verses, in order"""
        out = collections.defaultdict(list)
        for i, words in enumerate(self.sets):
            for word in words:
                out[word].append(i)
        return dict(out)

    def counts(self):
        """word -> how many verses hold it"""
        return collections.Counter(word for words in self.sets for word in words)


def one_number(db):
    """Old Greek number -> the one kept for its dictionary word. Strong's list gives say, you and I several numbers each."""
    groups = collections.defaultdict(list)
    for r in db.execute("SELECT number, form, count FROM lemma WHERE language = 'G' AND count > 0"):
        number = str(r["number"])
        groups[r["form"]].append((number in SMALL, number in NUMERALS, r["count"], number))
    return {int(number): int(max(group)[3]) for group in groups.values() for *_, number in group}


def in_order(db, side):
    """The verse ids of a side, in Bible order."""
    return [r[0] for r in db.execute(f"SELECT id FROM verse WHERE plane {'=' if side == 'new' else '!='} 'greek' ORDER BY place")]


def holds(db, kind, more="", args=(), one=None):
    """(verse, word) for every telling word. more is a further AND. In the New Testament each old number becomes the one that is kept."""
    rows = db.execute(HOLDS[kind] + more, args)
    if kind != "new":
        return ((r["verse"], r["word"]) for r in rows)
    one = one or one_number(db)
    return ((r["verse"], one[r["word"]]) for r in rows if not r["form"][:1].isupper() and str(one[r["word"]]) not in SMALL | NUMERALS)


def _side(db, kind):
    refs, held = in_order(db, kind), collections.defaultdict(set)
    for verse, word in holds(db, kind):
        held[verse].add(word)
    return Verses(refs, [frozenset(held.get(r, ())) for r in refs])


def hebrew(db):
    """Every verse of the Hebrew Bible, the Aramaic ones with nothing in them."""
    return _side(db, "H")


def greek(db):
    """(the Hebrew Bible by the Greek words that stand behind it, the New Testament by its own). Names, number words and the smallest words are left out."""
    return _side(db, "old"), _side(db, "new")
