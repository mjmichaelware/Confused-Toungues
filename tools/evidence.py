"""Everything the book says about one word: uses, places, forms, and how the Greek and English carry it."""
import collections, functools, re
import xml.etree.ElementTree as ET
from corpus import DATA, LEX, bare, macula, one_number, parts, strip_accents, strongs, verses
from texts import NT, greek, TITLE
from translation import plain, GREEK_SMALL

C = collections.Counter
HSTEM = {"q": "qal", "N": "niphal", "p": "piel", "P": "pual", "h": "hiphil", "H": "hophal", "t": "hithpael", "o": "polel",
         "O": "polal", "r": "hithpolel", "m": "poel", "M": "poal", "k": "palel", "K": "pulal", "Q": "qal passive", "l": "pilpel",
         "L": "polpal", "f": "hithpalpel", "D": "nithpael", "j": "pealal", "i": "pilel", "u": "hothpaal", "c": "tiphil",
         "v": "hishtaphel", "w": "nithpalel", "y": "nithpoel", "z": "hithpoel"}
ASTEM = {"q": "peal", "Q": "peil", "u": "hithpeel", "p": "pael", "P": "ithpaal", "M": "hithpaal", "a": "aphel", "h": "haphel",
         "s": "saphel", "e": "shaphel", "H": "hophal", "i": "ithpeel", "t": "hishtaphel", "v": "ishtaphel", "w": "hithaphel",
         "o": "polel", "z": "ithpoel", "r": "hithpolel", "f": "hithpalpel", "b": "hephal", "c": "tiphel", "m": "poel", "l": "palpel",
         "L": "ithpalpel", "O": "ithpolel", "G": "ittaphal"}
SHAPE = {"p": "perfect", "q": "sequential perfect", "i": "imperfect", "w": "sequential imperfect", "h": "cohortative", "j": "jussive",
         "v": "imperative", "r": "participle", "s": "passive participle", "a": "infinitive absolute", "c": "infinitive construct"}
KIND = {"A": "adjective", "C": "conjunction", "D": "adverb", "N": "noun", "P": "pronoun", "R": "preposition", "S": "suffix", "T": "particle", "V": "verb"}


@functools.cache
def uses():
    """number -> [(ref, written piece without chant marks, morph, language)]"""
    out = collections.defaultdict(list)
    for ref, ws in verses():
        for w in ws:
            bits = w.text.split("/")
            ps = list(parts(w))
            for i, (n, m, lang) in enumerate(ps):
                if n:
                    out[n].append((ref, strip_accents(bits[i]) if i < len(bits) else "", m, lang))
    return out


@functools.cache
def verse_sets():
    out = collections.defaultdict(set)
    for n, us in uses().items():
        for r, *_ in us:
            out[r].add(n)
    return out


def kjv_list(line):
    """Strong's list of King James renderings. Its brackets sit inside other brackets, so they are peeled from the inside out."""
    line = re.sub(r"[×+]", "", line)
    while True:
        less = re.sub(r"\([^()]*\)", "", line)
        if less == line:
            break
        line = less
    parts = (" ".join(x.split()).strip(".") for x in re.split("[,;]", line.replace("(", "").replace(")", "")))
    return [x for x in parts if x]


@functools.cache
def old_usage():
    """number -> the King James renderings listed in Strong's 1890 dictionary."""
    return {int(e.get("id")[1:]): " ".join("".join(u.itertext()).split()).rstrip(".")
            for e in ET.parse(DATA / "lex" / "HebrewStrong.xml").iter(LEX + "entry") if (u := e.find(LEX + "usage")) is not None}


@functools.cache
def greek_words():
    """Greek Strong number -> (dictionary form, count, Counter of glosses, Counter of books)"""
    lem, gl, bk = collections.defaultdict(C), collections.defaultdict(C), collections.defaultdict(C)
    for g in greek():
        lem[g.n][g.lemma] += 1
        gl[g.n][re.sub(r"[\[\]-]", "", g.gloss).strip()] += 1
        bk[g.n][g.ref.split(".")[0]] += 1
    return {n: (c.most_common(1)[0][0], sum(c.values()), gl[n], bk[n]) for n, c in lem.items()}


@functools.cache
def greek_verse_sets(exact=False):
    """Verse -> Greek numbers. Exact keeps you-one and you-many apart; otherwise each dictionary word has one number."""
    out = collections.defaultdict(set)
    for g in greek():
        out[g.ref].add(g.n if exact else int(one_number().get(str(g.n), g.n)))
    return out


@functools.cache
def _links():
    to_g, to_h, to_e, tr = (collections.defaultdict(C) for _ in range(4))
    shown = collections.defaultdict(C)
    for r in macula():
        if not r["n"]:
            continue
        if r["gs"]:
            to_g[r["n"]][int(r["gs"])] += 1
            to_h[int(r["gs"])][r["n"]] += 1
            shown[int(r["gs"])][r["greek"]] += 1
        e = plain(r["gloss"])
        if e:
            to_e[r["n"]][e] += 1
        tr[r["n"]][r["tr"]] += 1
    return to_g, to_h, to_e, tr, shown


def greek_form(n):
    g = greek_words().get(n)
    return g[0] if g else _links()[4][n].most_common(1)[0][0] if _links()[4][n] else f"G{n}"


def old_greek(n, top=4, least=2):
    """Greek words behind a Hebrew word, biggest first: [(number, form, times, percent of all matched places)]."""
    c = C({g: k for g, k in _links()[0][n].items() if str(g) not in GREEK_SMALL or n in SMALL_OK})
    t = sum(c.values()) + unnumbered()[n]
    return [(g, greek_form(g), k, round(100 * k / t)) for g, k in c.most_common(top) if k >= least]


@functools.cache
def unnumbered():
    """Places where the Greek partner is a word outside the New Testament's numbered list."""
    return C(r["n"] for r in macula() if not r["gs"] and bare(r["greek"]))


def other_greek(n):
    """(share of matched places with an unnumbered partner, its commonest written forms)"""
    c = C(r["greek"].lower() for r in _rows(n) if not r["gs"] and bare(r["greek"]))
    t = sum(c.values()) + sum(k for g, k in _links()[0][n].items() if str(g) not in GREEK_SMALL or n in SMALL_OK)
    return round(100 * sum(c.values()) / t) if t else 0, [f for f, _ in c.most_common() if f.isalpha()][:2]


@functools.cache
def _by_number():
    out = collections.defaultdict(list)
    for r in macula():
        out[r["n"]].append(r)
    return out


def _rows(n):
    return _by_number()[n]


SMALL_OK = {259, 1931, 589, 3605, 6213, 120}


def behind(g, top=6, least=2):
    """Hebrew words behind a Greek word."""
    c = _links()[1][g]
    t = sum(c.values())
    return [(h, strongs()[h]["word"], k, round(100 * k / t)) for h, k in c.most_common(top) if k >= least and h in strongs()], t


def english(n, top=5, least=1):
    c = _links()[2][n]
    t = sum(c.values()) or 1
    return [(e, k, round(100 * k / t)) for e, k in c.most_common(top) if k >= least]


def books(n, top=5):
    return C(r.split(".")[0] for r, *_ in uses()[n]).most_common(top)


def stems(n):
    c = C()
    for _, _, m, lang in uses()[n]:
        if m[:1] == "V" and len(m) > 1:
            c[(HSTEM if lang == "H" else ASTEM).get(m[1], "stem " + m[1])] += 1
    return c


def latin_letters(n):
    """Plain spelling aid from Strong's transliteration."""
    return strongs()[n]["xlit"]


def count(code):
    """'H157' or 'G3056' -> number of uses."""
    n = int(code[1:])
    return len(uses()[n]) if code[0] == "H" else greek_words()[n][1]


def has(code, ref):
    n = int(code[1:])
    return n in (greek_verse_sets(True) if ref.split(".")[0] in NT else verse_sets())[ref]


def both(codes, book=None):
    """Verses holding every one of these words."""
    side = greek_verse_sets(True) if codes[0][0] == "G" else verse_sets()
    ns = {int(c[1:]) for c in codes}
    return [r for r, s in side.items() if ns <= s and (not book or r.startswith(book + "."))]


def word_line(code):
    """One dense evidence line for a Hebrew or Greek word."""
    n = int(code[1:])
    if code[0] == "H":
        s, k = strongs()[n], len(uses()[n])
        o = [f"{s['word']} {s['xlit']} ({code})", f"{k} use{'s' * (k != 1)}: " + ", ".join(f"{TITLE[b]} {c}" for b, c in books(n, 4))]
        if old_usage().get(n):
            u = kjv_list(old_usage()[n])
            o.append("King James has " + ", ".join(u[:9]) + (" and more" if len(u) > 9 else ""))
        g = old_greek(n, 3, 2 if k > 4 else 1)
        r, fs = other_greek(n)
        if g or r:
            o.append("old Greek " + ", ".join([f"{f} {p}%" for _, f, _, p in g if p] + ([f"{r}% other words such as {' and '.join(fs)}"] if r >= 10 else [])))
        return "; ".join(o)
    f, k, gl, bk = greek_words()[n]
    o = [f"{f} ({code})", f"{k} New Testament use{'s' * (k != 1)}: " + ", ".join(f"{TITLE[b]} {c}" for b, c in bk.most_common(4))]
    g = list(dict.fromkeys(x.strip(".") for x, _ in gl.most_common(5) if x.strip(".")))
    if g:
        o.append("study glosses " + ", ".join(g[:4]))
    h, t = behind(n, 3)
    if h:
        o.append("in the Greek Old Testament it stands for " + ", ".join(f"{w} {strongs()[a]['xlit']} {p}%" for a, w, _, p in h if p))
    return "; ".join(o)
