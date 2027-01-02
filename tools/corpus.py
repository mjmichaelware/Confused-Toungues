"""Load the pinned open texts once, for every other tool. Nothing here measures anything."""
import collections, csv, functools, os, re, sqlite3, unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

DATA = Path(os.environ.get("CT_DATA", "sources"))
OSIS = "{http://www.bibletechnologies.net/2003/OSIS/namespace}"
LEX = "{http://openscriptures.github.com/morphhb/namespace}"
BOOKS = ("Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov "
         "Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal").split()
MACULA = ("GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO "
          "ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL").split()
M2O = dict(zip(MACULA, BOOKS))
NAMES = ("Genesis|Exodus|Leviticus|Numbers|Deuteronomy|Joshua|Judges|Ruth|1 Samuel|2 Samuel|1 Kings|2 Kings|"
         "1 Chronicles|2 Chronicles|Ezra|Nehemiah|Esther|Job|Psalms|Proverbs|Ecclesiastes|Song of Solomon|Isaiah|"
         "Jeremiah|Lamentations|Ezekiel|Daniel|Hosea|Joel|Amos|Obadiah|Jonah|Micah|Nahum|Habakkuk|Zephaniah|"
         "Haggai|Zechariah|Malachi").split("|")
POETIC = {"Ps", "Prov", "Job"}  # the three books with the other accent system
ATNAH = "\u0591"
PINS = {  # repository -> commit every number in the book was measured on
    "openscriptures/morphhb": "db6c5c9b46b8f39346f10915ddb1a70dcd429901",
    "openscriptures/HebrewLexicon": "21c9add13bc727d3a951361778e97e3ff7afd1ce",
    "Clear-Bible/macula-hebrew": "47db250bd55d0d8577f2a94fba114ef16c35b23c",
    "scrollmapper/bible_databases": "59b18c5af5845728c275d5b7178ad0d024172b1f",
}
# expected layout under $CT_DATA: oshb/wlc/*.xml, lex/HebrewStrong.xml, src/mh.tsv, xr/0.db .. xr/6.db

Word = collections.namedtuple("Word", "text lemma morph")


@functools.cache
def verses():
    """[(osisID, [Word])] for the Westminster Leningrad Codex in book order."""
    out = []
    for b in BOOKS:
        for v in ET.parse(DATA / "oshb" / "wlc" / f"{b}.xml").iter(OSIS + "verse"):
            if v.get("osisID"):
                out.append((v.get("osisID"), [Word("".join(w.itertext()), w.get("lemma") or "", w.get("morph") or "")
                                              for w in v if w.tag == OSIS + "w"]))
    return out


def parts(word):
    """Yield (lemma number or None, morph part, language) for every joined piece of a written word."""
    lang, morphs = word.morph[:1], word.morph[1:].split("/")
    for lemma, morph in zip(word.lemma.split("/"), morphs):
        d = re.search(r"\d+", lemma)
        yield (int(d.group()) if d else None), morph, lang


def content(words):
    """Lemma numbers of nouns, verbs and adjectives, in order."""
    return [n for w in words for n, m, _ in parts(w) if n and m[:1] in "NVA" and m]


@functools.cache
def contents():
    return [content(ws) for _, ws in verses()]


@functools.cache
def strongs():
    """number -> dict(word, xlit, pos, lang, gloss, root)"""
    out = {}
    for e in ET.parse(DATA / "lex" / "HebrewStrong.xml").iter(LEX + "entry"):
        w, src, mean = e.find(LEX + "w"), e.find(LEX + "source"), e.find(LEX + "meaning")
        defs = ["".join(d.itertext()).strip() for d in mean.iter(LEX + "def")] if mean is not None else []
        ref = src.find(LEX + "w") if src is not None else None
        out[int(e.get("id")[1:])] = dict(
            word=w.text or "", xlit=w.get("xlit") or "", pos=w.get("pos") or "",
            lang=w.get("{http://www.w3.org/XML/1998/namespace}lang") or "",
            defs=defs, source=" ".join("".join(src.itertext()).split()) if src is not None else "",
            root=int(ref.get("src")[1:]) if ref is not None and re.match(r"H\d+$", ref.get("src") or "") else None)
    return out


GREEK_SMALL = {"3588", "2532", "1161", "1722", "1519", "1537", "846", "3739", "1909", "575", "4314", "2596", "3756", "3361", "1063",
               "3754", "1487", "1510", "3326", "1223", "5259", "4012", "5613", "2443", "302", "1473", "4771", "3956", "1438", "3778", ""}
NUMERALS = {"1417", "5140", "5064", "4002", "1803", "2033", "3638", "1767", "1176", "1427", "1501", "5144", "5062", "4004", "1835", "1440", "3589", "1540",
            "1250", "5145", "5071", "4001", "1812", "5507", "5505", "3461", "4413", "1208", "5154", "5067", "3991", "1623", "1442", "3590", "1766", "1182",
            "1520", "1733", "1180", "1178", "3783", "1367", "5153", "4000"}  # number words link lists, not thoughts


@functools.cache
def one_number():
    """Old number -> the one number kept for its dictionary word. Strong's list gives say, you and I several each."""
    lem = collections.defaultdict(collections.Counter)
    with open(DATA / "src" / "mg.tsv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            n = re.match(r"\d*", r["strong"] or "").group()
            if n:
                lem[n][r["lemma"]] += 1
    group = collections.defaultdict(list)
    for n, c in lem.items():
        group[c.most_common(1)[0][0]].append((n in GREEK_SMALL, n in NUMERALS, c.total(), n))
    return {n: max(g)[3] for g in group.values() for *_, n in g}


SWAPPED = str.maketrans("χξΧΞ", "ξχΞΧ")  # the source has chi and xi the wrong way round in its whole Greek column


@functools.cache
def macula():
    """Rows with a Strong number: dict(ref, n, text, translit, greek, gs, gloss, stem, morph, lang).

    The file gives joined pieces (the, and, in, his) old numbers with a letter, such as 1886a. Those get n = 0,
    or else Dothan (1886) would own every "the"."""
    out = []
    with open(DATA / "src" / "mh.tsv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            d = re.match(r"\d+", r["strongnumberx"] or "")
            if d:
                b, cv = r["ref"].split("!")[0].split(" ")
                joined = r["strongnumberx"][-1].isalpha() and r["pos"] in ("suffix", "particle", "preposition", "conjunction")
                out.append(dict(ref=f"{M2O[b]}.{cv.replace(':', '.')}", n=0 if joined else int(d.group()), text=r["text"], tr=r["transliteration"],
                                greek=re.sub(r'"?\{[^}]*\}"?', "", r["greek"] or "").translate(SWAPPED).strip(), gs=re.match(r"\d*", r["greekstrong"] or "").group(),
                                gloss=(r["gloss"] or "").replace(".", " ").replace("i(es)", "y").strip().lower(),
                                word=r["xml:id"][9:12], stem=r["stem"], morph=r["morph"], lang=r["lang"], cls=r["class"], pos=r["pos"]))
    number = collections.defaultdict(collections.Counter)
    for r in out:
        if r["gs"]:
            number[bare(r["greek"])][r["gs"]] += 1
    for r in out:  # a third of the gaps are forms numbered elsewhere in the same file
        c = not r["gs"] and number.get(bare(r["greek"]))
        if c and c.most_common(1)[0][1] >= .95 * sum(c.values()):
            r["gs"] = c.most_common(1)[0][0]
    stem = {}
    for r in _greek_nouns():
        stem.setdefault(r[0], set()).add(r[1])
    for r in out:  # plain noun endings on a stem that only one numbered word has
        f = bare(r["greek"])
        if f and not r["gs"] and r["pos"] in ("noun", "adjective"):
            for k in range(1, 4):
                s = stem.get(f[:-k]) if f[-k:] in ENDINGS else None
                if s and len(f) - k >= 4:
                    r["gs"] = min(s) if len(s) == 1 else ""
                    break
    for r in out:
        r["gs"] = one_number().get(r["gs"], r["gs"])
    return out


ENDINGS = set("α ας αν αι ων αις η ης ην ος ου ω ον οι οις ους ε ι ες εσι σι υς υν".split())


@functools.cache
def _greek_nouns():
    """(stem, number) for every noun and adjective of the New Testament."""
    out = set()
    with open(DATA / "src" / "mg.tsv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            n, w = re.match(r"\d*", r["strong"] or "").group(), bare(r["normalized"] or "")
            if n and r["class"] in ("noun", "adj"):
                out |= {(w[:-k], n) for k in range(1, 4) if w[-k:] in ENDINGS}
    return out


def bare(greek):
    """Greek letters only, lower case, no accents."""
    return "".join(c for c in unicodedata.normalize("NFD", greek.lower()) if c.isalpha())


@functools.cache
def crossrefs():
    """Distinct directed links: (book, ch, v, book, ch, v) -> votes. The database copies hold every row twice, the SQL files once, and a range only as its first and its last verse."""
    out = {}
    for i in range(7):
        c = sqlite3.connect(DATA / "xr" / f"{i}.db")
        for r in c.execute("select from_book,from_chapter,from_verse,to_book,to_chapter,to_verse_start,to_verse_end,votes from cross_references"):
            out[r[:7]] = r[7]
    return out


def human(osis):
    b, c, v = osis.split(".")
    return f"{NAMES[BOOKS.index(b)]} {c}:{v}"


def strip_accents(t):
    """Drop cantillation, keep vowels."""
    return re.sub("[\u0591-\u05AF\u05BD\u05BF\u05C0\u05C3/]", "", t)


def consonants(t):
    return re.sub("[^\u05D0-\u05EA]", "", t)
