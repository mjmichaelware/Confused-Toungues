"""Places in the Bible and where people think they were, each with how sure the writers on it are. From OpenBible.info's public data; only its points are used."""

import collections
import difflib
import json
import re
import unicodedata

from src.data.fetch import checked

LIKE = .8  # how near a word's spelling has to come to one of the place's English names


def _text(line):
    """'another name for <ancient id="aa01373">Ur 2</ancient>' -> 'another name for Ur'"""
    return re.sub(r" \d+\b(?! ?km)", "", re.sub(r"<[^>]+>", "", line)) if "<" in line else line


def _spot(found, near):
    """One guess: what it says, the name on today's map, east, north, and how sure the writers are, out of 100."""
    at = (found["resolutions"] or [{}])[0]
    east, north = (round(float(x), 4) for x in at["lonlat"].split(",")) if at.get("lonlat") else (None, None)
    return [_text(found["description"]), near.get(at.get("modern_basis_id"), ""), east, north, max(0, min(100, round(found["score"]["time_total"] / 10)))]


def places():
    """(id, name, kind, [spot], [its names in English Bibles], [verses in English numbers])"""
    with open(checked("data/ancient.jsonl"), encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            near = {key: value["name"] for key, value in row.get("modern_associations", {}).items()}
            kinds = [k for k in row["types"] if k != "special"]
            yield (row["id"], re.sub(r" \d+$", "", row["friendly_id"]), " or ".join(kinds) or "place", [_spot(x, near) for x in row["identifications"]],
                   list(row.get("translation_name_counts", ())), [v["osis"] for v in row.get("verses", ())])


def _flat(text):
    return re.sub("[^a-z]", "", unicodedata.normalize("NFD", text.lower()))


def _like(names, word):
    """How near a word of the dictionary comes to one of the names, or to one word of a longer name."""
    tries = {_flat(x) for name in names for x in (name, *name.split(" "))}
    spelled = {_flat(x) for x in (word["sound"], word["gloss"].split(" ")[-1], *re.split("[,;]", word["renderings"])[:6])}
    return max((difflib.SequenceMatcher(None, a, b).ratio() for a in tries for b in spelled if a and b), default=0)


def join(rows, verses, held, lemma):
    """(place id, language, number, verse) for the word that names each place. Joined by the verses they share and then by spelling, never by spelling alone.

    verses: English number -> [(verse, language)]; held: verse -> {(language, number)} of its names; lemma: (language, number) -> its row.
    """
    for place, name, _, _, called, refs in rows:
        here = collections.defaultdict(set)
        for ref in refs:
            for verse, language in verses.get(ref, ()):
                here[language].add(verse)
        for language, found in here.items():
            count = collections.Counter(word for verse in found for word in held.get(verse, ()))
            best = max(((_like([*called, name], lemma[word]), k, word) for word, k in count.items() if 2 * k >= len(found)), default=None)
            if best and best[0] >= LIKE:
                yield from ((place, *best[2], verse) for verse in sorted(found) if best[2] in held[verse])
