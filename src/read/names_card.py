"""A name is a word, and the story often turns on it. The card gives what a verse says the name means, and keeps the old dictionary's guess apart."""

import functools
import json
import re
from pathlib import Path

from src.data.books import title


@functools.cache
def _told():
    """word -> the verse that explains the name, and the words it does it with"""
    return {row["word"]: row for row in json.loads(Path(__file__).with_name("names.json").read_text(encoding="utf-8"))}


def card(db, code):
    """Who it is, where the name is first met, and what the text makes of it. None for a word that is not a name."""
    language, number = code[0], int(code[1:])
    row = db.execute("SELECT * FROM lemma WHERE language = ? AND number = ?", (language, number)).fetchone()
    told = _told().get(code)
    if not row or not (row["name"] or told or (language == "G" and row["form"][:1].isupper())):
        return None
    first = db.execute("SELECT u.verse FROM use u JOIN verse v ON v.id = u.verse WHERE u.language = ? AND lemma = ? ORDER BY place LIMIT 1", (language, number)).fetchone()
    out = {"word": code, "form": row["form"], "sound": row["sound"], "gloss": row["gloss"], "count": row["count"], "first": first and [first["verse"], title(first["verse"])],
           "dictionary": "; ".join(x for x in row["senses"].split("; ") if not re.search(r"\d", x)), "told": None}
    if told:
        words = [db.execute("SELECT number, form, sound, gloss FROM lemma WHERE language = ? AND number = ?", (w[0], int(w[1:]))).fetchone() for w in told["by"]]
        out["told"] = {"verse": told["verse"], "title": title(told["verse"]), "says": told["says"], "outside": told.get("outside", ""),
                       "by": [{"word": f"{language}{w['number']}", "form": w["form"], "sound": w["sound"], "gloss": w["gloss"]} for w in words]}
    return out
