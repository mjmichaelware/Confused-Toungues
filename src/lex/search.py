"""Find a word by Hebrew letters, by sound, by meaning or by number, and find a verse from words half remembered."""

import functools
import re

from src.data.clean import fold, greek_letters, letters
from src.data.load_lexicon import king_james
from src.lex.sound import say

SAME = (("tz", "z"), ("ts", "z"), ("ph", "f"), ("ck", "k"), ("kh", "h"), ("ch", "h"), ("sch", "sh"), ("q", "k"), ("c", "k"), ("w", "v"), ("j", "y"),
        ("x", "ks"), ("ei", "e"), ("ai", "a"), ("ee", "i"), ("oo", "u"), ("'", ""), ("’", ""), ("-", ""))


@functools.lru_cache(maxsize=50000)
def heard(sound):
    """One spelling for sounds people write many ways: hesed, chesed and khesed are all 'hesed'."""
    line = sound.lower()
    for a, b in SAME:
        line = line.replace(a, b)
    line = re.sub(r"(.)\1+", r"\1", re.sub("[^a-z]", "", line))
    return line[:-1] if line.endswith("h") and line[-2:-1] in "aeo" and len(line) > 3 else line


def _list(db):
    return db.execute("SELECT language, number, form, sound, gloss, count, rank, name, renderings FROM lemma WHERE count > 0").fetchall()


def words(db, text, top=12):
    """[{language, number, word, sound, gloss, count, how}], best first. Hebrew letters, then sound, then gloss, then number."""
    text = text.strip()
    if not text:
        return []
    found = {}

    def add(row, score, how):
        key = (row["language"], row["number"])
        score += min(row["count"], 900) / 1000 - .5 * bool(row["name"])
        if score > found.get(key, (0,))[0]:
            found[key] = (score, how, row)

    rows, number = _list(db), re.fullmatch(r"([hg]?)\s*0*(\d{1,4})", text.lower())
    if number:
        for row in rows:
            if row["number"] == int(number[2]) and number[1].upper() in ("", row["language"]):
                add(row, 50, "number")
    elif letters(text):
        want, exact = letters(text), say(text)
        for row in rows:
            if row["language"] == "H":
                have = letters(row["form"])
                if have == want:
                    add(row, 40 + (row["sound"] == exact), "letters")
                elif len(want) >= 3 and (want.startswith(have) or want.endswith(have)) and len(have) >= 3:
                    add(row, 10 + len(have), "letters inside")
        for row in db.execute("SELECT lemma, count(*) c FROM word WHERE bare = ? AND lemma IS NOT NULL GROUP BY lemma", (want,)):
            hit = next((r for r in rows if r["language"] == "H" and r["number"] == row["lemma"]), None)
            if hit:
                add(hit, 30 + min(row["c"], 9), "written form")
    elif greek_letters(text) and re.search("[α-ωἀ-῾]", text.lower()):
        for row in rows:
            if row["language"] == "G" and greek_letters(row["form"]) == greek_letters(text):
                add(row, 40, "letters")
    else:
        _by_english(rows, text, add)
    best = sorted(found.values(), key=lambda f: (-f[0], f[2]["language"] != "H", f[2]["number"]))[:top]
    return [{"language": r["language"], "number": r["number"], "word": r["form"], "sound": r["sound"], "gloss": r["gloss"], "count": r["count"], "how": how}
            for _, how, r in best]


def _by_english(rows, text, add):
    """Latin letters are a sound or a meaning; try both, and let an exact hit of either kind win."""
    ear, mind = heard(text), fold(text)
    inside, tight = f" {mind} ", _squash(mind)
    for row in rows:
        sound = heard(row["sound"])
        if sound == ear:
            add(row, 31 if row["sound"] == text.lower() else 27, "sound")
        elif len(ear) >= 4 and sound and _near(sound, ear):
            add(row, 8, "near sound")
        if not mind:
            continue
        glosses, line, old, squashed, folded = _english(row["gloss"], row["renderings"])
        if mind in glosses:
            add(row, 28 - .15 * glosses.index(mind), "meaning")
        elif inside in line:
            add(row, 18, "meaning")
        elif tight in old or len(mind) >= 8 and tight in squashed:
            add(row, 20 + min(row["count"], 400) / 60, "old rendering")
        elif inside in folded:
            add(row, 14, "old rendering")


@functools.lru_cache(maxsize=50000)
def _english(gloss, renderings):
    """The English beside one word, made ready once: its glosses, them in one line, the King James words without spaces, and that whole line twice."""
    glosses = [fold(x) for x in gloss.split(",")]
    return glosses, f" {' '.join(glosses)} ", {_squash(x) for x in king_james(renderings)}, _squash(renderings), f" {fold(renderings)} "


def _squash(text):
    return re.sub("[^a-z]", "", text.lower())


def _near(a, b):
    """True when one letter changed, missing or added turns one into the other."""
    if abs(len(a) - len(b)) > 1:
        return False
    i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return a[i + 1:] == b[i + 1:] or a[i + 1:] == b[i:] or a[i:] == b[i + 1:]


COMMON = set("the a an of to and in is it that he she they you your i not for be was were will with his her their my me him them as on all are do does who which".split())


def verses(db, text, top=8):
    """[{id, verse, plane, text}]: the nearest wording in the English versions. Every telling word if possible, else most of them."""
    every = list(dict.fromkeys(fold(text).split()))
    telling = [w for w in every if w not in COMMON] or every
    if not telling:
        return []
    for asked in (" ".join(f'"{w}"' for w in telling), " OR ".join(f'"{w}"' for w in telling)):
        rows = db.execute("SELECT verse, plane, rank FROM search WHERE search MATCH ? ORDER BY rank LIMIT 60", (asked,)).fetchall()
        if rows:
            break
    score = {}
    for row in rows:
        held = score.setdefault(row["verse"], [0, row["plane"]])
        held[0] += -row["rank"]  # a verse that fits in two versions counts twice
    best = sorted(score, key=lambda v: -score[v][0])[:top]
    out = []
    for verse in best:
        plane = score[verse][1]
        line = db.execute("SELECT text FROM version WHERE plane = ? AND verse = ?", (plane, verse)).fetchone()["text"]
        here = db.execute("SELECT id FROM verse WHERE english_id = ? ORDER BY place", (verse,)).fetchone()
        if here:
            out.append({"id": here["id"], "verse": verse, "plane": plane, "text": line})
    return out
