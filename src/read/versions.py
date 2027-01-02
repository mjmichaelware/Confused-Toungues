"""What stands beside a verse: five English versions with the words they part on, and the Greek."""

import functools
import json
import re
from pathlib import Path

from src.claim.find import COMMON, tokens
from src.data.load_english import ENGLISH, plain

NOTES = Path(__file__).parents[1] / "lex" / "notes.json"
SMALL = COMMON | {"into", "upon", "shall", "might", "every", "before", "after", "also", "out", "let", "both", "may"}
FEW = 2  # a word is marked when no more than this many of the five have it


@functools.cache
def _notes():
    return json.loads(NOTES.read_text(encoding="utf-8"))


@functools.lru_cache(4096)
def _telling(word):
    """The word in the shape it is compared in, or an empty text for one of the small words every version shuffles."""
    found = tokens(word)
    return found[0] if found and found[0] not in SMALL and re.search("[A-Za-z]{3}", word) else ""


def beside(db, english):
    """[{code, name, text, parts}] with the King James first. parts holds the places, among the words of a text, that two versions or fewer share."""
    texts = dict(db.execute("SELECT plane, text FROM version WHERE verse = ? AND plane != 'latin'", (english,)).fetchall())
    shapes = {code: [_telling(w) for w in plain(text).split()] for code, text in texts.items()}
    have = [set(s) for s in shapes.values()]
    return [{"code": code, "name": name, "text": texts[code],
             "parts": [i for i, shape in enumerate(shapes[code]) if shape and len(have) > FEW and sum(shape in h for h in have) <= FEW]} for code, (name, _) in ENGLISH.items() if code in texts]


def greek(db, ref, plane):
    """The Greek of a verse: the page itself in the New Testament, a witness in the Old. [{at, text, sound, gloss, number, note}], the old partner of each Hebrew word where one is matched."""
    if plane == "greek":
        rows = db.execute("SELECT position AS at, text, sound, gloss, lemma AS number FROM word WHERE verse = ? ORDER BY position", (ref,)).fetchall()
    else:
        rows = db.execute("SELECT p.position AS at, p.greek AS text, l.sound, l.gloss, l.number FROM piece p JOIN lemma l ON l.language = 'G' AND l.number = p.greek_lemma "
                          "WHERE p.verse = ? AND p.greek != '' AND p.position IS NOT NULL AND p.kind IN ('noun', 'verb', 'adjective', 'adverb') ORDER BY p.part", (ref,)).fetchall()
    notes = {code: row["note"] for code, row in _notes().items() if row["verse"] == ref}
    return [dict(r) | {"note": notes.get(f"G{r['number']}", "")} for r in rows]
