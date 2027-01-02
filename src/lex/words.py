"""The words of the Hebrew Bible held in memory, for the modules that compare each word with all the others."""

import collections
import functools
import json
from pathlib import Path

from src.data.clean import letters, reading
from src.lex.sound import say

Use = collections.namedtuple("Use", "verse position part text tag tongue")
Piece = collections.namedtuple("Piece", "verse lemma gloss greek greek_lemma tag kind")
HAND = {row["number"]: row["gloss"] for row in json.loads(Path(__file__).with_name("glosses.json").read_text(encoding="utf-8"))}
C = collections.Counter


def _gathered(pairs):
    out = collections.defaultdict(list)
    for key, value in pairs:
        out[key].append(value)
    return out


class Words:
    def __init__(self, db):
        self.db = db
        self.lemma = {row["number"]: row for row in db.execute("SELECT * FROM lemma WHERE language = 'H'")}
        self.greek = {row["number"]: row for row in db.execute("SELECT * FROM lemma WHERE language = 'G'")}
        self.rank = {n: row["rank"] for n, row in self.lemma.items() if row["rank"]}
        self.order = sorted(self.rank, key=self.rank.get)

    @functools.cached_property
    def uses(self):
        """number -> [Use] in Bible order"""
        out = collections.defaultdict(list)
        for n, *rest in self.db.execute("SELECT lemma, u.verse, position, part, text, tag, tongue FROM use u JOIN verse v ON v.id = u.verse "
                                        "WHERE language = 'H' ORDER BY place, position, part"):
            out[n].append(Use(*rest))
        return out

    @functools.cached_property
    def greek_uses(self):
        """number -> its verses in order, one for each use"""
        return _gathered(self.db.execute("SELECT lemma, u.verse FROM use u JOIN verse v ON v.id = u.verse WHERE language = 'G' ORDER BY place, position"))

    @functools.cached_property
    def numbers(self):
        """verse -> its numbers in order"""
        return _gathered(self.db.execute("SELECT u.verse, lemma FROM use u JOIN verse v ON v.id = u.verse WHERE language = 'H' ORDER BY place, position, part"))

    @functools.cached_property
    def length(self):
        """verse -> how many written words it has"""
        return dict(self.db.execute("SELECT verse, count(*) FROM word GROUP BY verse"))

    @functools.cached_property
    def hebrew_verses(self):
        return self.db.execute("SELECT count(*) FROM verse WHERE plane != 'greek'").fetchone()[0]

    @functools.cached_property
    def chapters(self):
        """Every Hebrew chapter, as the front of its verses' names."""
        return {verse.rsplit(".", 1)[0] for verse in self.numbers}

    @functools.cached_property
    def holding(self):
        """number with a rank -> the set of verses it is in"""
        out = collections.defaultdict(set)
        for verse, numbers in self.numbers.items():
            for n in numbers:
                if n in self.rank:
                    out[n].add(verse)
        return out

    @functools.cached_property
    def pieces(self):
        """number -> [Piece] from MACULA; 0 holds joined pieces such as 'the'"""
        out = collections.defaultdict(list)
        for row in self.db.execute("SELECT p.verse, lemma, gloss, greek, greek_lemma, tag, kind FROM piece p JOIN verse v ON v.id = p.verse "
                                   "WHERE lemma IS NOT NULL ORDER BY place, part"):
            out[row["lemma"]].append(Piece(*row))
        return out

    @functools.cached_property
    def spelled(self):
        """bare letters -> numbers, commonest first"""
        out = collections.defaultdict(list)
        for n in self.order:
            out[letters(self.lemma[n]["form"])].append(n)
        return out

    def tag(self, n):
        """What a list needs to name a word."""
        row = self.lemma[n]
        return {"number": n, "word": row["form"], "sound": row["sound"] or say(row["form"]), "gloss": row["gloss"].split(",")[0]}

    def spellings(self, n):
        """Counter of (written form without chant marks, its sound)"""
        return C((reading(u.text), say(u.text, u.tag[:1] == "V" and u.tag[2:3] == "p")) for u in self.uses[n])
