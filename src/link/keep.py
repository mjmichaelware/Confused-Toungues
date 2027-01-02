"""Only links that clear the floor are kept, each pair once, the earlier verse first, and never a word's link mixed with a verse's or a passage's."""

import collections
import functools
import json

from src.link.sort import sort

PLANES = ("word", "verse", "passage")  # the same words in the same order, the same rare words in any order, two stretches with several such verses
ENDS = ("\u05E1", "\u05E4")  # the scribes' closed and open marks
LEAST = 2  # verses on each side that a passage link needs


def passages(db):
    """[[verse ids]]: runs of verses between the scribes' marks. A book and a psalm end one too. Chapters are late and often cut in the wrong place."""
    out, last = [], None
    for r in db.execute("SELECT v.id, v.book, v.chapter, (SELECT after FROM word w WHERE w.verse = v.id ORDER BY position DESC LIMIT 1) AS after FROM verse v WHERE v.plane != 'greek' ORDER BY v.place"):
        here = (r["book"], r["chapter"] if r["book"] == "Ps" else 0)
        if last is None or last != here:
            out.append([])
        out[-1].append(r["id"])
        last = None if any(mark in (r["after"] or "") for mark in ENDS) else here
    return out


def join(links, every):
    """{(passage, passage): [(bits, verse, verse)]} for passages where two or more verses of one answer two or more of the other. Each verse is used once, strongest first."""
    home = {verse: i for i, part in enumerate(every) for verse in part}
    found, used = collections.defaultdict(list), set()
    for bits, a, b in sorted(links, key=lambda x: (-x[0], x[1], x[2])):
        pair = home.get(a), home.get(b)
        if None not in pair and pair[0] != pair[1] and not {(pair, a), (pair, b)} & used:
            used |= {(pair, a), (pair, b)}
            found[pair].append((bits, a, b))
    return {pair: rows for pair, rows in found.items() if len(rows) >= LEAST}


def listed(db):
    """A question to ask of two verses: 1 if the public list has the pair in either direction, 0 if not, 2 if nobody can tell from this copy.

    The copy gives only the first and the last verse of a range, as two rows with the same votes. A verse between two such rows may have been in the range.
    """
    english = dict(db.execute("SELECT id, english_id FROM verse").fetchall())

    @functools.lru_cache(4000)
    def points_to(verse):
        out = collections.defaultdict(lambda: collections.defaultdict(list))
        for there, votes in db.execute("SELECT first, votes FROM listed WHERE verse = ?", (verse,)):
            chapter, number = there.rsplit(".", 1)
            out[chapter][votes].append(int(number))
        return out

    def one_way(a, b):
        chapter, number = b.rsplit(".", 1)
        rows, number = points_to(a).get(chapter, {}).values(), int(number)
        return 1 if any(number in r for r in rows) else 2 if any(min(r) < number < max(r) for r in rows) else 0

    def ask(a, b):
        found = {one_way(english[a], english[b]), one_way(english[b], english[a])}
        return 1 if 1 in found else max(found)
    return ask


class Keeper:
    """Gathers links and writes them in one go."""

    def __init__(self, db, words):
        """words: verse -> its telling words in the language of a link, by language"""
        self.place = dict(db.execute("SELECT id, place FROM verse").fetchall())
        self.db, self.words, self.ask, self.rows = db, words, listed(db), {}

    def add(self, a, b, plane, language, bits, shared, kind=None, known=None):
        """Keep one link. kind and known are worked out from the two verses unless they are given. The same pair in the same plane and language twice is a mistake and stops the work."""
        if self.place[a] > self.place[b]:
            a, b = b, a
        key = (a, b, plane, language)
        if a == b or plane not in PLANES or key in self.rows:
            raise ValueError(f"not a new link: {key}")
        kind = kind or sort(self.words[language].get(a, frozenset()), self.words[language].get(b, frozenset()))
        self.rows[key] = (*key, round(bits, 2), json.dumps(shared, separators=(",", ":")), int(self.ask(a, b) if known is None else known), kind)

    def write(self):
        """Put every link in the table in place of the old ones. Returns how many of each kind."""
        self.db.execute("DELETE FROM link")
        self.db.executemany("INSERT INTO link VALUES (?,?,?,?,?,?,?,?)", [self.rows[k] for k in sorted(self.rows, key=lambda k: (self.place[k[0]], self.place[k[1]], k[2], k[3]))])
        return dict(collections.Counter(f"{k[2]} {k[3]}" for k in self.rows))
