"""The reading texts around the Hebrew: King James, Latin, Greek New Testament, and verse-number maps."""
import collections, csv, functools, re
import xml.etree.ElementTree as ET
from corpus import DATA, OSIS, M2O, BOOKS, NAMES, macula, verses, strip_accents

NT = ("Matt Mark Luke John Acts Rom 1Cor 2Cor Gal Eph Phil Col 1Thess 2Thess 1Tim 2Tim Titus Phlm Heb Jas "
      "1Pet 2Pet 1John 2John 3John Jude Rev").split()
NT_MACULA = ("MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS "
             "1PE 2PE 1JN 2JN 3JN JUD REV").split()
NT_NAMES = ("Matthew|Mark|Luke|John|Acts|Romans|1 Corinthians|2 Corinthians|Galatians|Ephesians|Philippians|Colossians|"
            "1 Thessalonians|2 Thessalonians|1 Timothy|2 Timothy|Titus|Philemon|Hebrews|James|1 Peter|2 Peter|1 John|"
            "2 John|3 John|Jude|Revelation").split("|")
TITLE = dict(zip(BOOKS + NT, NAMES + NT_NAMES))
PINS_EXTRA = {
    "Clear-Bible/macula-greek": "8423afe47b9e8f24b7772e808af45c7159a6fe7e",
    "seven1m/open-bibles": "3c3298f0e12b14f279c3080851e07745d8403d0a",
}


def title(ref):
    b, c, v = ref.split(".")
    return f"{TITLE[b]} {c}:{v}"


@functools.cache
def kjv():
    """osisID -> King James text. Notes and headings are left out."""
    out, now = collections.defaultdict(list), None

    def walk(e, skip):
        nonlocal now
        if e.tag == OSIS + "verse":
            now = e.get("osisID") if e.get("sID") else (None if e.get("eID") else now)
        skip = skip or e.tag in (OSIS + "note", OSIS + "title")
        if now and not skip and e.text:
            out[now].append(e.text)
        for c in e:
            walk(c, skip)
            if now and not skip and c.tail:
                out[now].append(c.tail)

    walk(ET.parse(DATA / "kjv.xml").getroot(), False)
    return {k: " ".join("".join(v).replace("¶", "").split()) for k, v in out.items()}


@functools.cache
def _map():
    full, part = {}, {}
    for v in ET.parse(DATA / "oshb" / "wlc" / "VerseMap.xml").iter("{http://www.APTBibleTools.com/namespace}verse"):
        a, b = v.get("wlc").split("!")[0], v.get("kjv").split("!")[0]
        (full if v.get("type") == "full" else part).setdefault(a, b)
    return full, part


def english_ref(ref):
    """Hebrew verse number -> King James verse number."""
    full, part = _map()
    return full.get(ref) or part.get(ref) or ref


@functools.cache
def hebrew_ref_map():
    return {english_ref(r): r for r, _ in verses()}


@functools.cache
def latin():
    out, book, ch, now = collections.defaultdict(list), None, None, None
    ids = dict(M2O, **dict(zip(NT_MACULA, NT)))
    for b in ET.parse(DATA / "src" / "lat.xml").getroot().iter("book"):
        book, now = ids.get(b.get("id")), None
        for e in b.iter():
            if e.tag == "c":
                ch = e.get("id")
            elif e.tag == "v":
                now = f"{book}.{ch}.{e.get('id')}" if book else None
            elif e.tag == "ve":
                now = None
            if now and e.tail:
                out[now].append(e.tail)
    return {k: " ".join("".join(v).split()) for k, v in out.items()}


G = collections.namedtuple("G", "ref text after lemma n gloss morph cls")


@functools.cache
def greek():
    ids, out = dict(zip(NT_MACULA, NT)), []
    with open(DATA / "src" / "mg.tsv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            b, cv = r["ref"].split("!")[0].split(" ")
            d = re.match(r"\d+", r["strong"] or "")
            out.append(G(f"{ids[b]}.{cv.replace(':', '.')}", r["text"], r["after"], r["lemma"],
                         int(d.group()) if d else 0, (r["english"] or r["gloss"] or "").strip().lower(), r["morph"], r["class"]))
    return out


@functools.cache
def greek_verses():
    out = collections.defaultdict(list)
    for g in greek():
        out[g.ref].append(g)
    return out


@functools.cache
def hebrew_text():
    """Verse -> pointed Hebrew without the chant marks."""
    return {r: " ".join(strip_accents(w.text) for w in ws).replace("\u05be ", "\u05be") for r, ws in verses()}


@functools.cache
def macula_by(key):
    """MACULA's word pieces gathered by one of their columns: "ref" for reading a verse word by word, "n" for every use of a word."""
    out = collections.defaultdict(list)
    for r in macula():
        out[r[key]].append(r)
    return out


def verse_text(ref):
    """(original text, King James text)"""
    if ref.split(".")[0] in NT:
        return re.sub(r"([,.;·])(?=\S)", r"\1 ", "".join(g.text + g.after for g in greek_verses()[ref])).strip(), kjv().get(ref, "")
    return hebrew_text()[ref], kjv().get(english_ref(ref), "")
