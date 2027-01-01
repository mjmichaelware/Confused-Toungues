"""One computed page for each of the commonest Hebrew words. Every line is a fact from the pinned data, never prose."""
import collections, functools, math, re
from pathlib import Path
from corpus import consonants, human, macula, parts, strip_accents, strongs, verses
from evidence import KIND, SHAPE, behind, books, english, old_greek, old_usage, other_greek, stems, uses, _links
from linking import names
from say import say
from texts import english_ref, kjv, title, TITLE

ROOT = Path(__file__).resolve().parent.parent
HOW_MANY = 800
C = collections.Counter
TWINS = ["בכ", "דר", "הח", "חת", "וי", "וז", "גנ", "טמ", "סמ", "עצ", "שת", "כנ", "הת"]


@functools.cache
def ranked():
    """Lemma numbers of every word that is not a name, commonest first."""
    skip = names()
    c = {n: len(u) for n, u in uses().items() if n in strongs() and strongs()[n]["lang"] != "arc" and n not in skip and not proper(n)}
    return sorted(c, key=lambda n: (-c[n], n))


def proper(n):
    return sum(m[:2] == "Np" for _, _, m, _ in uses()[n]) * 2 > len(uses()[n])


@functools.cache
def rank():
    return {n: i + 1 for i, n in enumerate(ranked())}


def wid(n):
    return f"W-{rank()[n]:04d}"


@functools.cache
def total():
    return sum(len(uses()[n]) for n in ranked())


@functools.cache
def spoken():
    """number -> Counter of (form without chant marks, sound), from the accented text."""
    out = collections.defaultdict(C)
    for _, ws in verses():
        for w in ws:
            bits = w.text.split("/")
            for i, (n, m, _) in enumerate(parts(w)):
                if n and i < len(bits):
                    out[n][(strip_accents(bits[i]), say(bits[i], m[:1] == "V" and m[2:3] == "p"))] += 1
    return out


@functools.cache
def verse_info():
    """ref -> (numbers in the verse that have a rank, written words, whether it holds a name)"""
    out, rk = {}, rank()
    for ref, ws in verses():
        ns = [n for w in ws for n, *_ in parts(w) if n]
        out[ref] = ([n for n in ns if n in rk], ws, sum(n not in rk for n in ns))
    return out


def example(n):
    """The verse whose other words are the commonest: 4 to 14 written words, few names."""
    best = None
    for ref in dict.fromkeys(r for r, *_ in uses()[n]):
        ns, ws, strange = verse_info()[ref]
        if 4 <= len(ws) <= 14:
            k = (max([rank()[x] for x in ns if x != n] or [1]) + 150 * strange + 8 * len(ws), ref)
            best = min(best or k, k)
    return best and best[1]


@functools.cache
def verse_sets():
    out = collections.defaultdict(set)
    for ref, (ns, *_ ) in verse_info().items():
        for n in ns:
            out[n].add(ref)
    return out


def company(n, top=4):
    """Words that share its verses more than chance would give."""
    vs, big = verse_sets(), len(verses())
    c = C(x for r in vs[n] for x in set(verse_info()[r][0]) if x != n and len(vs[x]) < 1500)
    s = {x: k * math.log2(k * big / (len(vs[n]) * len(vs[x]))) for x, k in c.items() if k >= 2}
    return [(x, c[x]) for x in sorted(s, key=lambda x: (-s[x], x))[:top] if s[x] > 3]


@functools.cache
def spelled():
    out = collections.defaultdict(list)
    for n in ranked():
        out[consonants(strongs()[n]["word"])].append(n)
    return out


def look_alikes(n):
    """(same letters, one twin letter apart), commonest first."""
    k = consonants(strongs()[n]["word"])
    same = [x for x in spelled()[k] if x != n]
    near = set()
    for i, c in enumerate(k):
        for t in TWINS:
            if c in t:
                near |= set(spelled().get(k[:i] + t.replace(c, "") + k[i + 1:], []))
    return same[:3], sorted(near, key=rank().get)[:3]


@functools.cache
def chosen():
    """Glosses written by hand for the commonest words."""
    return {int(k): v for x in (ROOT / "book" / "glosses.txt").read_text().replace("\n", " ").split(";") for k, v in [x.strip().split(" ", 1)]}


def king_james(n):
    """Renderings listed in Strong's 1890 dictionary, signs and brackets removed."""
    return [y for x in re.split(r",(?![^(]*\))", old_usage().get(n, "")) if (y := re.sub(r"[×+]|\([^)]*\)", "", x).strip())]


def gloss(n):
    """One short English label: the hand-written one, else the commonest study gloss."""
    e = english(n, 1)
    return chosen().get(n) or (re.sub("^(than|o|so|more) ", "", e[0][0]) if e else (king_james(n) or strongs()[n]["defs"] or ["no one-word gloss"])[0])


def tag(n):
    """Short name of a word for lists: Hebrew, sound, gloss."""
    return f"{strongs()[n]['word']} {say(strongs()[n]['word'])} ({gloss(n).split(',')[0]})"


def shapes(n):
    return C(SHAPE.get(m[2], m[2]) for _, _, m, lang in uses()[n] if m[:1] == "V" and len(m) > 2).most_common(4)


def kinds(n):
    return ", ".join(KIND.get(k, k) for k, c in C(m[:1] for _, _, m, _ in uses()[n]).most_common(2) if c * 10 >= len(uses()[n]))


def pct(k, t):
    return f"{100 * k / t:.0f}%"


def page(n, running):
    s, us = strongs()[n], uses()[n]
    t = len(us)
    gl = english(n, 5)
    o = [f"#### {wid(n)} {s['word']} {say(s['word'])}: {gloss(n)}"]
    o.append(f"ENTRY: H{n}; {kinds(n)}; {t:,} uses; the words up to here cover {100 * running / total():.1f}% of the text")
    o.append("WHERE: " + ", ".join(f"{TITLE[b]} {c}" for b, c in books(n, 5)))
    st = stems(n).most_common(5)
    if st:
        o.append("STEMS: " + ", ".join(f"{a} {c:,}" for a, c in st) + ". SHAPES: " + ", ".join(f"{a} {c:,}" for a, c in shapes(n)))
    fs = spoken()[n].most_common(4)
    o.append(f"WRITTEN: {len({f for f, _ in spoken()[n]}):,} spelling{'s' * (len(spoken()[n]) != 1)}; " + ", ".join(f"{f} {x} {c:,}" for (f, x), c in fs))
    if len(gl) > 1:
        o.append("ENGLISH: " + ", ".join(f"{e} {p}%" for e, _, p in gl if p))
    if king_james(n):
        o.append("KING JAMES: " + ", ".join(king_james(n)[:8]))
    gs = []
    for g, form, _, p in old_greek(n, 3):
        others = [f"{w} {q}%" for h, w, _, q in behind(g, 4)[0] if h != n and q >= 5][:2]
        if p:
            gs.append(f"{form} {p}%" + (f" (also stands for {', '.join(others)})" if others else ""))
    r, fs = other_greek(n)
    if r >= 10:
        gs.append(f"{r}% other words such as {' and '.join(fs)}")
    if gs:
        o.append("GREEK: " + "; ".join(gs))
    same, near = look_alikes(n)
    if same:
        o.append("SAME LETTERS: " + ", ".join(tag(x) for x in same))
    if near:
        o.append("LOOKS LIKE: " + ", ".join(tag(x) for x in near))
    co = company(n)
    if co:
        o.append("KEEPS COMPANY WITH: " + ", ".join(f"{tag(x)} {k}" for x, k in co))
    ex = example(n)
    if ex:
        ns, ws, _ = verse_info()[ex]
        o.append(f"READ: {title(ex)} " + " ".join(strip_accents(w.text) for w in ws))
        o.append("SOUND: " + " ".join(say_word(w) for w in ws))
        er = english_ref(ex)
        o.append(f"KJV{'' if er == ex else ' ' + er.split('.', 1)[1].replace('.', ':')}: {kjv()[er]}")
        need = sorted({x for x in ns if rank()[x] < rank()[n]}, key=rank().get)
        new = sorted({x for x in ns if rank()[x] > rank()[n]}, key=rank().get)
        o.append("NEEDS: " + (" ".join(wid(x) for x in need) or "nothing earlier") + ("; comes later: " + ", ".join(tag(x) for x in new) if new else ""))
    return o


def say_word(w):
    """A whole written word, joined pieces together."""
    m = w.morph[1:].split("/")[-1]
    return say(w.text.replace("/", ""), any(x[:1] == "V" and x[2:3] == "p" for x in w.morph[1:].split("/")) or (m[:1] == "V" and m[2:3] == "p"))


def render(how_many=HOW_MANY):
    out, run, sec = [], 0, None
    for i, n in enumerate(ranked()[:how_many]):
        if i % 50 == 0:
            out.append(f"### Words {i + 1} to {min(i + 50, how_many)}")
        run += len(uses()[n])
        out += page(n, run)
    return out


if __name__ == "__main__":
    r = render()
    print(len(" ".join(r).split()), "words")
    for k in (0, 40, 300, 700):
        i = [j for j, x in enumerate(r) if x.startswith(f"#### W-{k + 1:04d}")][0]
        print("\n".join(r[i:i + 15]), "\n")
