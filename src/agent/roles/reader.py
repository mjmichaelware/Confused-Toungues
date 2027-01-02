"""The Reader turns what you said, typed or photographed into a clean question: which claim, which verses, which words. It never answers."""

import collections
import contextlib
import difflib
import functools
import re

from src.claim import find
from src.data.books import title
from src.data.clean import fold, greek_letters, letters
from src.data.store import connect
from src.lex import refs, search

ONES = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * n for n, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
EMPTY = set("ok okay so um uh well hey yo dude actually basically honestly literally right please say says said tell me show read look up open bring what whats does do did is the in that there verse verses chapter passage bible "
            "hebrew greek about mean means real really original text about of for at to a and can you i it from".split())  # what may stand beside a place without adding a question
TAIL = re.compile(r"[\s,]*\b(?:right|huh|yeah|yes|no|true|correct|is that (?:true|right|so|real|even in there|in there|in the bible)|is (?:it|this) true|where is that|lol|smh)\s*[?.!]*$", re.I)
WORD = re.compile(r"(?:what(?:'?s| is| does| do)?\s+(?:the\s+)?(?:word\s+)?|define\s+|meaning of\s+)(?P<word>[\w'’-]+)(?:\s+(?:really\s+)?means?)?$|"
                  r"(?:what(?:'?s| is| was)?\s+)?(?:the\s+)?(?P<tongue>hebrew|greek)(?:\s+word)?\s+for\s+(?P<english>[\w' -]+)$", re.I)
MANY = 3
LESSON = re.compile(r"\b(?:teach|quiz|test|drill|practi[cs]e|train)(?: me| with me)?\b|\blessons?\b|\b(?:learn|start)\b.*\b(?:hebrew|letters|alphabet|alef)\b", re.I)
SURE, MAYBE, AHEAD = 7.0, 3.5, 1.15  # a claim this strong is taken; a weaker one only when the words are really there; and one hardly ahead of the next needs a question
QUOTE, RUN, HALF = .8, .7, .6  # the share of the telling words a verse must hold to be taken; of all the words, when they stand in a row; and to be offered


def numbers(text):
    """'genesis two twenty one' and 'gen 2 v 21' as 'genesis 2:21'. Numbers that do not follow the name of a book stay as they were said."""
    out = []  # words, and the numbers after a book as int
    for w in re.sub(r"\b(?:chapters?|ch\.?)\s+(?=\w+)", "", text, flags=re.I).split():
        low, after = w.lower().strip(".,?!"), bool(out) and (isinstance(out[-1], int) or _book(out))
        value = TENS.get(low) or ONES.get(low) or (int(low) if low.isdecimal() and len(low) < 4 else None)
        said, held = ONES.get(low) or TENS.get(low), out[-1] if after and isinstance(out[-1], int) else 0
        if said and held and (held % 100 == 0 or held % 10 == 0 and said < 10 and low in ONES and held != 10):  # one hundred nineteen, and twenty one
            out[-1] += said
        elif after and low == "hundred" and isinstance(out[-1], int):
            out[-1] *= 100
        elif after and value:
            out.append(value)
        elif not (after and re.fullmatch(r"(?:v|vs|vv|verses?|and)", low) and isinstance(out[-1], int) and low != "and"):
            out.append(w)
    line = ""
    for i, w in enumerate(out):
        line += f":{w}" if isinstance(w, int) and i > 1 and isinstance(out[i - 1], int) and ":" not in line.split()[-1] else f" {w}"
    return line.strip()


def _book(before):
    """True when the words before a number end in the name of a book: 'john', or 'second kings'."""
    names = [w for w in before if isinstance(w, str)][-2:]
    return bool(names) and before[-1] == names[-1] and bool(refs.book_of(names[-1]) or refs.book_of(" ".join(names)))


@functools.lru_cache(maxsize=2)
def _vocabulary(path):
    """{word: how often} for every English word the Reader has met: in the versions, in the claims and in their other wordings."""
    with contextlib.closing(connect(path, readonly=True)) as db:
        lines = db.execute("SELECT text FROM version WHERE plane IN ('kjv', 'web') UNION ALL SELECT claim FROM claim UNION ALL SELECT text FROM wording")
        return collections.Counter(w for line in lines for w in fold(line[0]).split())


def mend(db, text):
    """Each word that is no word, turned into the nearest one that is. Names of books count as words."""
    known, out = _vocabulary(db.execute("PRAGMA database_list").fetchone()["file"]), []
    for w in text.split():
        low = fold(w)
        if len(low) < 4 or not low.isalpha() or low in known or low in find.COMMON or refs.book_of(low):
            out.append(w)
            continue
        pool = [k for k in known if k[0] == low[0] and abs(len(k) - len(low)) < 3] + [name for name in refs.NAMES if name[0] == low[0]]
        near = difflib.get_close_matches(low, pool, 3, .8)
        out.append(max(near, key=lambda k: (round(difflib.SequenceMatcher(None, k, low).ratio(), 1), known[k])) if near else w)
    return " ".join(out)


def _word(db, text):
    """The word asked about, when the question is about one word and the book has it."""
    asked = WORD.match(text.strip(" ?.!").lower())
    if letters(text) or greek_letters(text) and re.search("[α-ωἀ-῾]", text.lower()):
        line, tongue = text, ""
    elif asked:
        line, tongue = asked["word"] or asked["english"], {"hebrew": "H", "greek": "G"}.get(asked["tongue"] or "", "")
    else:
        line, tongue = text.strip(" ?.!"), ""
        if len(line.split()) != 1:
            return []
    found = [w for w in search.words(db, line) if w["how"] not in ("near sound", "letters inside") and tongue in ("", w["language"])]
    return found if asked or letters(text) or tongue or found and found[0]["how"] in ("sound", "number", "letters") else []


def _quote(db, text):
    """[(share of the telling words that are there, verse)], best first: a line half remembered."""
    asked = [w for w in dict.fromkeys(fold(text).split()) if w not in search.COMMON and w not in find.COMMON]
    out = []
    for v in search.verses(db, text, 4) if asked else ():
        have = set(fold(v["text"]).split())
        out.append((sum(w in have for w in asked) / len(asked), v["id"]))
    return sorted(out, key=lambda o: -o[0])


def _stands(db, said):
    """The first few verses with these words in this order, by English numbers."""
    rows = db.execute("SELECT verse FROM search WHERE search MATCH ? ORDER BY rank LIMIT 12", ('"' + " ".join(said) + '"',))
    return list(dict.fromkeys(r["verse"] for r in rows))[:MANY]


def _run(db, said):
    """The longest stretch of what was typed that stands word for word in a version: five words at least, or a shorter line that only one or two verses have."""
    if len(said) < 5 and not (1 < len(said) and len(_stands(db, said)) < MANY):
        return []
    for size in range(len(said), min(4, len(said) - 1), -1):
        for start in range(len(said) - size + 1):
            here = [db.execute("SELECT id FROM verse WHERE english_id = ? ORDER BY place", (ref,)).fetchone() for ref in _stands(db, said[start:start + size])]
            if any(here):
                return [(size / len(said), r["id"]) for r in dict.fromkeys(here) if r]
    return []


def _inside(db, text):
    """The claim whose own line, or one of whose other wordings, holds all that was typed, word for word."""
    line = f" {fold(text)} "
    if len(line) < 8:
        return None
    rows = db.execute("SELECT number, claim AS text FROM claim UNION ALL SELECT claim, text FROM wording")
    return next((r["number"] for r in rows if line in f" {fold(r['text'])} "), None)


def read(db, text):
    """{kind, verses, claims, words, named, question}. kind is claim, verse, word, lesson, unsure or nothing; what else was found stands beside it, named is True when the person gave a place, and an unsure Reader asks one short question."""
    text = " ".join(text.split())[:300]
    line = numbers(TAIL.sub("", text) or text)
    words = _word(db, line)
    if not words:
        line = numbers(mend(db, line))
        words = _word(db, line)
    places, rest = refs.find_all(line), line
    for _, start, end in reversed(places):
        rest = rest[:start] + rest[end:]
    rest = " ".join(w for w in fold(rest).split() if w not in EMPTY)
    verses = list(dict.fromkeys(v for place, _, _ in places for v in refs.verses(db, place)[:3]))[:3]
    claims = find.find(db, line)
    out = {"asked": text, "read": line, "verses": verses, "claims": claims, "words": words[:3], "named": bool(places), "question": ""}
    best, next_best = (*(c["score"] for c in claims), 0, 0)[:2]
    if verses and not rest:
        return out | {"kind": "verse"}
    if words and not verses:
        return out | {"kind": "word"}
    if LESSON.search(line) and best < SURE:
        return out | {"kind": "lesson"}
    if number := _inside(db, line):
        return out | {"kind": "claim", "claims": sorted(claims, key=lambda c: c["number"] != number) if any(c["number"] == number for c in claims) else [_claim(db, number), *claims][:3]}
    row = _run(db, fold(line).split()[:16]) if best < 2 * SURE else []
    if row and row[0][0] >= RUN:  # a line of the Bible, said almost whole
        return out | {"kind": "verse", "verses": [v for _, v in row]}
    quoted = _quote(db, rest or line)
    if best >= SURE and best >= AHEAD * next_best:
        return out | {"kind": "claim"}
    if verses:
        return out | {"kind": "verse"}
    if quoted and quoted[0][0] >= QUOTE and len(fold(line).split()) > 2:
        return out | {"kind": "verse", "verses": [v for share, v in quoted if share >= QUOTE][:3]}
    if best >= SURE:
        return out | {"kind": "unsure", "question": f"Do you mean “{claims[0]['claim']}” or “{claims[1]['claim']}”?"}
    if best >= MAYBE and best >= AHEAD * next_best and (_share(db, line, claims[0]["number"]) >= HALF or _alone(db, line, claims[0]["number"])):
        return out | {"kind": "claim"}
    if quoted and quoted[0][0] >= HALF:
        return out | {"kind": "unsure", "verses": [v for _, v in quoted][:3], "question": f"Is it {title(quoted[0][1])} you mean?"}
    if claims:
        return out | {"kind": "unsure", "question": f"Do you mean “{claims[0]['claim']}”?"}
    return out | {"kind": "nothing"}


def _claim(db, number):
    return {"number": number, "claim": db.execute("SELECT claim FROM claim WHERE number = ?", (number,)).fetchone()["claim"], "score": SURE}


def _share(db, line, number):
    """How much of what was typed the claim really has."""
    asked = set(find.tokens(line))
    have = set().union(*(find.tokens(r[0]) for r in db.execute("SELECT claim FROM claim WHERE number = ?1 UNION ALL SELECT text FROM wording WHERE claim = ?1", (number,))))
    return len(asked & have) / (len(asked) or 1)


def _alone(db, line, number):
    """True when a word was typed that this claim has and no other: rapture, or dinosaur."""
    have = collections.defaultdict(set)
    for r in db.execute("SELECT number, claim AS text FROM claim UNION ALL SELECT claim, text FROM wording"):
        for w in find.tokens(r["text"]):
            have[w].add(r["number"])
    return any(have.get(w) == {number} for w in find.tokens(line))
