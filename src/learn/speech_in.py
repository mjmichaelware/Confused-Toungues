"""You say it, the phone writes what it heard, and the two are set side by side. It never says wrong; it says what it heard."""

import re

from src.data.clean import letters, reading
from src.lex.search import heard as as_heard

# Letters that sound alike today, or did once, or that two accents say in two ways. Silent letters and vowel letters fall away.
ALIKE = str.maketrans({"ט": "ת", "ק": "כ", "ח": "כ", "ך": "כ", "ש": "ס", "ץ": "צ", "ם": "מ", "ן": "נ", "ף": "פ", "א": "", "ה": "", "ע": "", "ו": "", "י": ""})


def skeleton(text):
    """What is left of a Hebrew word when every difference of accent and spelling is let go."""
    return letters(text).translate(ALIKE)


def _same(said, row):
    if re.search("[א-ת]", said):
        return skeleton(said) == skeleton(row["text"])
    return as_heard(said) == as_heard(row["sound"])


def compare(rows, said):
    """rows have text and sound. Returns what was heard, which words of the page were in it, and one plain line."""
    words = re.findall(r"[\w\u0590-\u05FF'’]+", said)
    found, at = [], 0
    for place, row in enumerate(rows, 1):  # in the order of the verse; a word said twice is found once
        hit = next((i for i in range(at, len(words)) if _same(words[i], row)), None)
        if hit is not None:
            found.append(place)
            at = hit + 1
    if not words:
        line = "I did not hear anything. Try again closer to the phone."
    elif len(found) == len(rows):
        line = f"I heard {said}. That is what the page has."
    else:
        rest = [r for i, r in enumerate(rows, 1) if i not in found][:3]
        line = f"I heard {said}. The page also has " + ", ".join(f"{reading(r['text'])} ({r['sound']})" for r in rest) + "."
    return {"heard": said, "found": found, "line": line}


def verse(db, ref, said):
    return compare(db.execute("SELECT text, sound FROM word WHERE verse = ? ORDER BY position", (ref,)).fetchall(), said)
