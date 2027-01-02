"""The unit of learning is a pair. Some are chosen by hand, and the rest are made here from words that look alike and from the forms of one word."""

import collections
import functools
import itertools
import json
import re
import unicodedata
from pathlib import Path

from src.data.clean import letters, reading
from src.data.load_hebrew import verses
from src.lex.sound import DAGESH, VOWEL, marked, say
from src.lex.twins import look_alikes, same_letters
from src.lex.words import Words

HAND = Path(__file__).resolve().parents[2] / "book" / "contrasts.txt"
NAMES = {row["shape"]: row["name"] for row in json.loads((Path(__file__).resolve().parents[1] / "lex" / "letters.json").read_text(encoding="utf-8"))}
PLACES = ["first", "second", "third", "fourth", "fifth", "sixth"]
EARLY = {"בכ", "דר", "הח", "וז", "וי", "גנ"}  # letters that lesson 3 sets side by side
COMMON = 1200  # a pair of rarer words is not yet worth anyone's time
OFTEN = 2  # a form written once in the whole Bible is not one to drill
MOST = {"one and many": 90, "leaning": 60, "with the": 50}  # how many of each kind, commonest first
VERBS = 60
ASKING = re.compile(r"(has|have|had|is|are|was|did|does|do|will|shall|would|may|might|let|not) ", re.I)  # English word order of a question, from the verse and not from the form
NONE = "no vowel"
Pole = collections.namedtuple("Pole", "form sound shows verse at lemma")


def by_hand(text=None):
    """[(kind, pole form, pole form, mark, (shows, shows), (verse, verse), lesson)] as printed in the book."""
    out, kind = [], ""
    for place, line in enumerate((text or HAND.read_text(encoding="utf-8")).splitlines(), 1):
        if line.startswith("# "):
            kind = line[2:].split(",")[0].split(":")[0].lower()
        elif line.strip():
            part = [x.strip() for x in line.split(" | ")]
            if len(part) != 7 or " / " not in part[3] or not part[6].isdecimal():
                raise ValueError(f"contrasts.txt:{place} needs two forms, a mark, two meanings with / between, two verses and its lesson")
            out.append((kind, part[0], part[1], part[2], tuple(part[3].split(" / ")), (part[4], part[5]), int(part[6])))
    return out


def _vowels(form):
    """'a and e': the vowels a beginner hears, or 'none'."""
    return " and ".join(VOWEL[m] for _, marks in marked(form) for m in marks if m in VOWEL) or NONE


def _where(form, i):
    size = len(marked(form))
    return "the last letter" if i == size - 1 else f"the {PLACES[i]} letter" if i < len(PLACES) else "one letter"


def _dotted(form):
    return [DAGESH in marks for _, marks in marked(form)]


def _plain(ch):
    """The everyday shape of a letter that changes at the end of a word."""
    return ch if ch in NAMES else unicodedata.normalize("NFC", chr(ord(ch) + 1))


def difference(a, b):
    """What the eye can point at between two forms, in words; empty when it is more than one thing."""
    x, y = [ch for ch, _ in marked(a)], [ch for ch, _ in marked(b)]
    if x == y:
        if _vowels(a) != _vowels(b):
            return f"the vowels: {_vowels(a)}, or {_vowels(b)}"
        spots = [i for i, (p, q) in enumerate(zip(_dotted(a), _dotted(b))) if p != q]
        return f"a dot in {_where(a, spots[0])}" if len(spots) == 1 else ""
    if len(x) == len(y):
        spots = [i for i, (p, q) in enumerate(zip(x, y)) if p != q]
        if len(spots) == 1:
            return f"{_where(a, spots[0])}: {NAMES[_plain(x[spots[0]])]}, or {NAMES[_plain(y[spots[0]])]}"
    return ""


class Poles:
    """Forms that stand alone as a whole written word, by their number and grammar, each with the easiest verse to meet it in."""

    def __init__(self, words):
        self.words, self.found, self.any = words, collections.defaultdict(lambda: collections.defaultdict(list)), collections.defaultdict(lambda: collections.defaultdict(list))
        for r in words.db.execute("SELECT w.verse, position, text, sound, lemma, grammar, gloss FROM word w JOIN verse v ON v.id = w.verse WHERE plane = 'hebrew' AND lemma IS NOT NULL ORDER BY place, position"):
            look, row = reading(r["text"]), (r["verse"], r["position"], r["sound"], r["gloss"])
            self.found[r["lemma"], r["grammar"]][look].append(row)
            if "/" not in r["grammar"]:
                self.any[r["lemma"]][look].append(row)

    @functools.cached_property
    def ease(self):
        """verse -> how hard it is to meet something in: its rarest word, its names, its length."""
        rank = self.words.rank
        return {v: max([rank[n] for n in numbers if n in rank] or [1]) + 150 * sum(n not in rank for n in numbers) + 8 * abs(self.words.length[v] - 8) for v, numbers in self.words.numbers.items()}

    def _pole(self, looks, n):
        looks = {look: rows for look, rows in (looks or {}).items() if len(rows) >= OFTEN and _vowels(look) != NONE}  # a form without vowels is a margin case
        if not looks:
            return None
        look, rows = max(looks.items(), key=lambda kv: (len(kv[1]), kv[0]))
        verse, at, sound, _ = min(rows, key=lambda r: (self.ease.get(r[0], 9999), r[0]))
        said = collections.Counter(gloss.removeprefix("of ") for *_, gloss in rows if gloss and not set("[(") & set(gloss) and not ASKING.match(gloss))
        return Pole(look, sound, said.most_common(1)[0][0] if said else "", verse, at, n)

    def form(self, n, grammar):
        return self._pole(self.found.get((n, grammar)), n)

    def plain(self, n):
        """A word as it usually stands when nothing is joined to it. It is named by its short gloss, which fits every form."""
        pole = self._pole(self.any.get(n), n)
        return pole and pole._replace(shows=self.words.lemma[n]["gloss"])


def _words(words, poles):
    """Two different words that share their letters, or all but one look-alike letter."""
    for kind, near in (("vowels", same_letters), ("letters", look_alikes)):
        for n in words.order[:COMMON]:
            for m in near(words, n, 6):
                if words.rank[n] < words.rank.get(m, 0) <= COMMON:
                    a, b = poles.plain(n), poles.plain(m)
                    if a and b and a.shows != b.shows:
                        mark = difference(a.form, b.form)
                        swap = {x for x, y in zip(letters(a.form), letters(b.form)) if x != y} | {y for x, y in zip(letters(a.form), letters(b.form)) if x != y}
                        early = any(swap <= set(pair) for pair in EARLY)
                        yield kind, a, b, mark, 7 if mark.startswith("a dot") else 6 if kind == "vowels" else 3 if early else 4


PAIRS = [  # kind, grammar of one pole, grammar of the other, lesson, mark when the eye cannot say it in one thing
    ("did, will do", "HV{}p3ms", "HV{}i3ms", 26, "nothing on the front, or a yod: done, or not done"),
    ("will do, and did", "HV{}i3ms", "HC/V{}w3ms", 27, "and on the front, with an a, turns will into did"),
    ("did, one who does", "HV{}p3ms", "HV{}rmsa", 29, ""),
    ("I, you", "HV{}p1cs", "HV{}p2ms", 25, "the ending: ti is I, ta is you"),
    ("did, do it", "HV{}p3ms", "HV{}v2ms", 30, ""),
]
STEMS = [  # lesson, the other stem, what a reader looks for, a check that it is really there
    ("N", 32, "nun on the front", lambda f: f[0] == "נ"),
    ("p", 33, "a dot in the middle letter and other vowels", lambda f: True),
    ("h", 34, "he on the front and i inside", lambda f: f[0] == "ה"),
    ("t", 35, "he and tav on the front", lambda f: f[:2] == "הת"),
]


def _longer(a, b):
    """One form has a letter that the other has not."""
    x, y = letters(a), letters(b)
    for one, other, way in ((x, y, "falls away"), (y, x, "comes in")):
        spots = [i for i in range(len(one)) if one[:i] + one[i + 1:] == other]
        if spots:
            return f"{NAMES[_plain(one[spots[0]])]} {way}"
    return ""


def _verbs(words, poles):
    verbs = [n for n in words.order[:400] if poles.form(n, "HVqp3ms")][:VERBS]
    for n in verbs:
        for kind, one, other, lesson, mark in PAIRS:
            a, b = poles.form(n, one.format("q")), poles.form(n, other.format("q"))
            if a and b and a.shows and b.shows and a.shows != b.shows and a.form != b.form:
                yield kind, a, b, mark or difference(a.form, b.form) or _longer(a.form, b.form), lesson
    for n in words.order[:COMMON]:
        a = poles.form(n, "HVqp3ms")
        for stem, lesson, mark, there in STEMS:
            b = a and poles.form(n, f"HV{stem}p3ms")
            if b and a.shows and b.shows and b.shows != a.shows and there(letters(b.form)):
                dot = any(_dotted(b.form)[1:2])
                yield "stems", a, b, mark if stem != "p" or dot else "the vowels; the middle letter will not take the dot", lesson


def _nouns(words, poles):
    for n in words.order[:COMMON]:
        for g in "mfb":
            one, many, tied, the = (poles.form(n, t) for t in (f"HNc{g}sa", f"HNc{g}pa", f"HNc{g}sc", f"HTd/Nc{g}sa"))
            if one and many and one.shows and many.shows:
                end = next((name for tail, name in (("ים", "im"), ("ות", "ot")) if letters(many.form).endswith(tail) and not letters(one.form).endswith(tail)), "")
                if end:
                    yield "one and many", one, many, f"the ending {end}, for more than one", 17
            if one and tied and tied.shows and one.form != tied.form:
                mark = difference(tied.form, one.form)
                yield "leaning", tied._replace(shows=f"{tied.shows} of"), one, f"{mark}; it shortens when it leans on the next word" if mark else "it shortens when it leans on the next word", 18
            if one and the and one.shows and the.shows.startswith("the "):
                yield "with the", the, one, "he on the front is the", 12


def made(words, poles):
    """Computed pairs, commonest first within each kind, as many as MOST allows."""
    count = collections.Counter()
    for source in (_words, _nouns, _verbs):
        for kind, a, b, mark, lesson in source(words, poles):
            if mark and count[kind] < MOST.get(kind, 999):
                count[kind] += 1
                yield kind, a, b, mark, lesson


def _told(words, form, shows, verse):
    """A hand-chosen form, found in the verse printed beside it."""
    for r in words.db.execute("SELECT position, text, lemma FROM word WHERE verse = ? ORDER BY position", (verse,)):
        if reading(r["text"]) == reading(form):
            return Pole(reading(form), say(r["text"]), shows, verse, r["position"], r["lemma"])
    raw = dict(verses())[verse]  # the form is a part of a written word, such as the king without the and before it
    for at, word in enumerate(raw, 1):
        bits, numbers = word.text.split("/"), word.lemma.split("/")
        for i in range(len(bits)):
            for j in range(i + 1, len(bits) + 1):
                if reading("".join(bits[i:j])) == reading(form):
                    number = next((int(d[0]) for n in reversed(numbers[i:j]) if (d := re.search(r"\d+", n))), None)
                    return Pole(reading(form), say("".join(bits[i:j])), shows, verse, at, number)
    raise ValueError(f"{form} is not in {verse}")


def build(db):
    """Fill the table: the hand-chosen pairs first, in the book's order, then the computed ones. Returns how many."""
    words = Words(db)
    rows, held = [], set()
    chosen = ((kind, _told(words, a, shows[0], at[0]), _told(words, b, shows[1], at[1]), mark, lesson) for kind, a, b, mark, shows, at, lesson in by_hand())
    for kind, a, b, mark, lesson in itertools.chain(chosen, made(words, Poles(words))):
        if frozenset((a.form, b.form)) not in held:
            held.add(frozenset((a.form, b.form)))
            rows.append((f"{a.form}|{b.form}", len(rows) + 1, kind, lesson, mark, *a, *b))
    db.executemany(f"INSERT INTO contrast VALUES ({','.join('?' * 17)})", rows)
    return len(rows)
