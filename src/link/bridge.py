"""Two verses in, the shortest provable road between them out. At most one verse in the middle, or no bridge at all."""

import functools
import json
import math
import random

from src.link.sets import COLUMN, COMMON, holds, one_number

FLOOR = 24.0  # bits a step needs; below this, shuffled text gives links just as strong
LEAST = 2  # words a step needs
PAIRS, SEED = 600, 1
NONE = "NO STRUCTURAL BRIDGE"


class Finder:
    """Roads between verses. Hebrew proves links inside the Hebrew Bible; Greek proves every link that touches the New Testament."""

    def __init__(self, db):
        self.db, self.one = db, one_number(db)
        self.numbers = {}
        for number, kept in self.one.items():
            self.numbers.setdefault(kept, []).append(number)
        self.size = {"old": db.execute("SELECT count(*) FROM verse WHERE plane != 'greek'").fetchone()[0],
                     "new": db.execute("SELECT count(*) FROM verse WHERE plane = 'greek' AND EXISTS (SELECT 1 FROM use WHERE use.verse = id AND language = 'G')").fetchone()[0]}
        self.side = functools.lru_cache(None)(self._side)
        self.verses = functools.lru_cache(8000)(self._verses)

    def _side(self, verse):
        row = self.db.execute("SELECT plane FROM verse WHERE id = ?", (verse,)).fetchone()
        if not row:
            raise KeyError(f"There is no verse {verse}")
        return "new" if row["plane"] == "greek" else "old"

    def words(self, verse):
        """The words of a verse that can prove a link: H numbers and G numbers."""
        if self.side(verse) == "new":
            return {f"G{w}" for _, w in holds(self.db, "new", " AND u.verse = ?", (verse,), self.one)}
        return {f"H{w}" for _, w in holds(self.db, "H", " AND u.verse = ?", (verse,))} | {f"G{w}" for _, w in holds(self.db, "old", " AND u.verse = ?", (verse,))}

    def stands(self, verse, word):
        """Where in a verse a proof word stands, as places among its written words. In the Hebrew Bible a Greek number points to the Hebrew word behind it."""
        number = int(word[1:])
        if word[0] == "H":
            rows = self.db.execute("SELECT DISTINCT position FROM use WHERE language = 'H' AND lemma = ? AND verse = ? ORDER BY position", (number, verse))
        elif self.side(verse) == "old":
            rows = self.db.execute("SELECT DISTINCT position FROM piece WHERE greek_lemma = ? AND verse = ? AND position IS NOT NULL ORDER BY position", (number, verse))
        else:
            numbers = self.numbers.get(self.one.get(number, number), [number])
            rows = self.db.execute(f"SELECT DISTINCT position FROM use WHERE language = 'G' AND lemma IN ({','.join('?' * len(numbers))}) AND verse = ? ORDER BY position", (*numbers, verse))
        return [r[0] for r in rows]

    def _verses(self, word, side):
        """The verses of one side that hold a word, or none when there are too many to prove anything."""
        kind, number = "H" if word[0] == "H" else side, int(word[1:])
        numbers = self.numbers.get(number, [number]) if kind == "new" else [number]
        found = {v for v, _ in holds(self.db, kind, f" AND {COLUMN[kind]} IN ({','.join('?' * len(numbers))}) LIMIT {(COMMON + 1) * len(numbers)}", numbers, self.one)}
        return tuple(found) if len(found) <= COMMON else ()

    def bits(self, word, a, b):
        """How surprising it is that one verse on each side both hold this word. Nothing for a word that is missing or too common on either."""
        left, right = len(self.verses(word, a)), len(self.verses(word, b))
        return math.log2(self.size[a] / left) + math.log2(self.size[b] / right) if left and right else 0.0

    def near(self, verse):
        """{verse: {word: bits}}: every verse of either Testament that shares a telling word with this one."""
        here, out = self.side(verse), {}
        for word in self.words(verse):
            for there in ("old", "new"):
                if (word[0] == "H") == (here == there == "old") and (value := self.bits(word, here, there)):
                    for other in self.verses(word, there):
                        if other != verse:
                            out.setdefault(other, {})[word] = value
        return out

    def bridge(self, a, b):
        """{state, direct, phrase, middle, shared, common}. Direct first, by rare words or by the same words in the same order; then the one verse whose
        weaker side is strongest."""
        from_a, from_b = self.near(a), self.near(b)
        direct = _step(from_a.get(b, {}))
        best = None
        for m in sorted(from_a.keys() & from_b.keys()):
            one, two = _step(from_a[m]), _step(from_b[m])
            weak = min(one["bits"], two["bits"])
            if _holds(one) and _holds(two) and (best is None or weak > best["bits"]):
                best = {"verse": m, "bits": weak, "first": one, "second": two}
        letter = "H" if self.side(a) == self.side(b) == "old" else "G"
        run = self.db.execute("SELECT bits, shared FROM link WHERE plane = 'word' AND verse_a IN (?, ?) AND verse_b IN (?, ?)", (a, b, a, b)).fetchone()
        return {"a": a, "b": b, "direct": direct if _holds(direct) else None, "phrase": {"bits": run["bits"], "words": json.loads(run["shared"])} if run else None, "middle": best, "shared": direct["words"],
                "common": sorted(w for w in (self.words(a) & self.words(b)) - set(direct["words"]) if w[0] == letter),
                "state": "direct" if _holds(direct) or run else "by way of" if best else NONE}


def _step(words):
    """The sum of a step, and its proof words with the strongest first."""
    return {"bits": sum(words.values()), "words": sorted(words, key=lambda w: (-words[w], w))}


def _holds(step):
    return len(step["words"]) >= LEAST and step["bits"] >= FLOOR


def luck(finder, pairs=PAIRS, seed=SEED):
    """How many of these random pairs get a bridge anyway. Verses are drawn from both Testaments."""
    rng = random.Random(seed)
    every = sorted(r[0] for r in finder.db.execute("SELECT id FROM verse WHERE plane != 'greek' OR EXISTS (SELECT 1 FROM use WHERE use.verse = id AND language = 'G')"))
    return {"random_pairs": pairs, "bridged_by_luck": sum(finder.bridge(*rng.sample(every, 2))["state"] != NONE for _ in range(pairs)), "floor_bits": FLOOR}


def no(found, rate):
    """What to say when there is no bridge: what the two do share, and how often luck alone would have built one."""
    share = f"They share {len(found['shared'])} telling word{'s' * (len(found['shared']) != 1)}" if found["shared"] else "They share no telling word"
    more = f", and {len(found['common'])} too common to prove anything" if found["common"] else ""
    return f"No bridge. {share}{more}. Luck alone builds a bridge between {rate['bridged_by_luck']} of {rate['random_pairs']} random pairs; a lower floor would only add to those."
