"""What the public site needs to find things with no server: the word lists and patterns of the three searches, the words, and an index of the English verses."""

import collections

from src.claim import find as claims
from src.data import clean
from src.lex import refs, search

ENDS = ("ing", "ed", "es", "s", "e")  # cut from a word before it is put in the index of verses, so that lies finds lie
ROWS = 1500  # words in one file


def stem(word):
    """web/js/away.js cuts a typed word the same way."""
    for end in ENDS:
        if word.endswith(end) and len(word) - len(end) >= 3:
            word = word[:-len(end)]
            break
    return word[:-1] + "i" if word.endswith("y") and len(word) > 3 else word


def lists(db):
    """The word lists and patterns, taken from the modules that own them."""
    script = lambda pattern: pattern.replace("(?P<", "(?<")  # noqa: E731  (the one thing JavaScript writes differently)
    return {"old": clean.OLD, "claim": {"common": sorted(claims.COMMON), "same": claims.SAME}, "heard": search.SAME, "common": sorted(search.COMMON), "ends": ENDS,
            "names": refs.NAMES, "order": refs.ORDER, "one": sorted(refs.ONE_CHAPTER), "also": sorted(refs.ALSO_WORDS), "place": script(refs.PLACE.pattern), "inside": script(refs.INSIDE.pattern),
            "english": dict(db.execute("SELECT id, english_id FROM verse WHERE english_id != id").fetchall())}


def asked(db):
    """[[number, claim, [telling words of each wording], [verses]]]"""
    lines, verses = claims._lines(db), collections.defaultdict(list)
    for number, verse in db.execute("SELECT claim, verse FROM claim_verse ORDER BY claim, place"):
        verses[number].append(verse)
    return [[number, claim, [sorted(s) for s in lines[number]], verses[number]] for number, claim in db.execute("SELECT number, claim FROM claim ORDER BY number")]


def words(db):
    """[language, number, form, sound, gloss, count, 1 for a name, King James words] for every word, in files of their own size."""
    rows = [[r["language"], r["number"], r["form"], r["sound"], r["gloss"], r["count"], int(bool(r["name"])), r["renderings"]] for r in search._list(db)]
    return [rows[at:at + ROWS] for at in range(0, len(rows), ROWS)]


def forms(db):
    """last letter -> {a word as written, without vowels: [[its number, how often]]}"""
    out = collections.defaultdict(lambda: collections.defaultdict(list))
    for bare, lemma, n in db.execute("SELECT bare, lemma, count(*) FROM word JOIN verse ON verse.id = word.verse WHERE lemma IS NOT NULL AND plane != 'greek' AND bare != '' GROUP BY bare, lemma"):
        out[bare[-1]][bare].append([lemma, n])
    return out


def index(db):
    """(first two letters -> {cut word: [verse, how often in all versions, verse, ...]}, length of each verse). Verses are counted from 0 and each is given as its distance from the one before."""
    every, place = [r[0] for r in db.execute("SELECT english_id FROM verse ORDER BY place")], {}
    for i, english in enumerate(every):
        place.setdefault(english, i)  # one English verse can be two Hebrew ones, where the title of a psalm has a number of its own
    held, longs = collections.defaultdict(collections.Counter), [0] * len(every)
    for verse, line in db.execute("SELECT verse, words FROM search"):
        if verse not in place:
            continue
        said = line.split()
        longs[place[verse]] = max(longs[place[verse]], len(said))
        for word in (stem(w) for w in said if w not in search.COMMON):
            held[word][place[verse]] += 1
    shards = collections.defaultdict(dict)
    for word, found in held.items():
        flat, last = [], 0
        for at, n in sorted(found.items()):
            flat += [at - last, n]
            last = at
        shards[word[:2]][word] = flat
    return shards, longs


def files(db):
    """(name, body) for every file of the search"""
    parts, (shards, longs) = words(db), index(db)
    yield "find/lists", lists(db) | {"parts": len(parts)}
    yield "find/claims", asked(db)
    yield "find/longs", longs
    for i, rows in enumerate(parts):
        yield f"find/words-{i}", rows
    for last, found in forms(db).items():
        yield f"find/form-{ord(last)}", found
    for first, found in shards.items():
        yield f"find/verse-{first}", found
