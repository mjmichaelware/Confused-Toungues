"""One computed page for each of the 929 chapters: how hard it is, what makes it itself, and where it reaches."""
import collections, functools, math
import numpy as np
from corpus import ATNAH, parts, strip_accents, strongs, verses
from evidence import SHAPE
from linking import names, score, sets
from texts import TITLE, title
from wordpages import HOW_MANY, rank, say_word, tag, verse_info, wid, uses

C = collections.Counter


@functools.cache
def chapters():
    out = collections.defaultdict(list)
    for ref, ws in verses():
        out[ref.rsplit(".", 1)[0]].append((ref, ws))
    return out


def share(ns, k):
    return 100 * sum(rank()[n] <= k for n in ns) / max(1, len(ns))


@functools.cache
def measures():
    """chapter -> dict of its numbers"""
    out = {}
    for ch, vs in chapters().items():
        ns = [n for r, _ in vs for n in verse_info()[r][0]]
        every = [n for _, v in vs for w in v for n, *_ in parts(w) if n and n in strongs()]
        common = [n for n in every if n not in names()]
        ws = sum(len(w) for _, w in vs)
        ar = sum(w.morph[:1] == "A" for _, v in vs for w in v)
        out[ch] = dict(ns=ns, all=common, names=100 * (1 - len(common) / max(1, len(every))), words=ws, aramaic=ar / max(1, ws), at300=share(ns, 300), at_all=share(ns, HOW_MANY), long=ws / len(vs))
    return out


@functools.cache
def easiest():
    """chapter -> place in the reading order: more known words first, shorter verses first, Aramaic last."""
    m = measures()
    o = sorted(m, key=lambda c: (m[c]["aramaic"] > .3, -(m[c]["at300"] + .5 * m[c]["at_all"] - .8 * m[c]["long"] - m[c]["names"]), c))
    return {c: i + 1 for i, c in enumerate(o)}


@functools.cache
def spread():
    """number -> how many chapters hold it"""
    return C(n for m in measures().values() for n in set(m["all"]))


@functools.cache
def chapter_links():
    """chapter -> [(score, verse, other verse, shared numbers)], strongest first, other chapters only"""
    ss = sets()
    keys, cnt, sc = score(ss)
    refs, n = [r for r, _ in verses()], len(ss)
    out = collections.defaultdict(list)
    for i in np.argsort(-sc, kind="stable")[:60000]:
        a, b = divmod(int(keys[i]), n)
        if cnt[i] > 1 and refs[a].rsplit(".", 1)[0] != refs[b].rsplit(".", 1)[0]:
            for x, y in ((a, b), (b, a)):
                c = refs[x].rsplit(".", 1)[0]
                if len(out[c]) < 3:
                    out[c].append((float(sc[i]), refs[x], refs[y], sorted(ss[x] & ss[y], key=lambda n: -rank().get(n, 9999))))
    return out


def kind(ch):
    """Which verb shapes carry the chapter."""
    c = C(m[2] for r, ws in chapters()[ch] for w in ws for m in w.morph[1:].split("/") if m[:1] == "V" and len(m) > 2)
    t = sum(c.values()) or 1
    return ", ".join(f"{SHAPE.get(k, k)} {100 * v / t:.0f}%" for k, v in c.most_common(3))


def easiest_verse(ch):
    best = None
    for r, ws in chapters()[ch]:
        ns, _, strange = verse_info()[r]
        if len(ws) >= 3 and ns:
            k = (max(rank()[n] for n in ns) + 200 * strange + 6 * len(ws), r)
            best = min(best or k, k)
    return best and best[1]


def halves(ch):
    """Where the main rest falls: first-half words out of all words, for verses that have one."""
    a = t = k = 0
    for _, ws in chapters()[ch]:
        i = next((i for i, w in enumerate(ws) if ATNAH in w.text), None)
        if i is not None:
            a, t, k = a + i + 1, t + len(ws), k + 1
    return k, 100 * a / t if t else 0


def page(ch):
    b, c = ch.split(".")
    vs, m = chapters()[ch], measures()[ch]
    o = [f"#### {TITLE[b]} {c}"]
    o.append(f"SIZE: {len(vs)} verses, {m['words']} words, {len(set(m['all']))} different words, {m['long']:.1f} words a verse" + (f"; {100 * m['aramaic']:.0f}% Aramaic" if m["aramaic"] > .02 else "") + (f"; {m['names']:.0f}% names" if m["names"] >= 10 else ""))
    o.append(f"READING ORDER: {easiest()[ch]} of 929; the Hebrew lists do not cover Aramaic" if m["aramaic"] > .5 else f"READING ORDER: {easiest()[ch]} of 929; common words known {m['at300']:.0f}% at 300, {m['at_all']:.0f}% at {HOW_MANY}")
    k, h = halves(ch)
    o.append("VERBS: " + kind(ch) + (f". MAIN REST: {k} of {len(vs)} verses, {h:.0f}% of the words before it" if k else ""))
    tf = C(m["all"])
    own = sorted(tf, key=lambda n: (-tf[n] * math.log2(929 / spread()[n]), n))[:4]
    o.append("ITS OWN WORDS: " + ", ".join(f"{tag(n)} {tf[n]}" for n in own))
    only = [n for n in sorted(tf, key=lambda n: rank().get(n, 9999)) if spread()[n] == 1 and len(uses()[n]) == tf[n]]
    if only:
        o.append(f"FOUND NOWHERE ELSE: {len(only)}; " + ", ".join(tag(n) for n in only[:3]))
    learn = [n for n, v in sorted(tf.items(), key=lambda x: (-x[1], x[0])) if 300 < rank().get(n, 9999) <= HOW_MANY][:6]
    if learn:
        o.append("LEARN FIRST: " + " ".join(wid(n) for n in learn))
    for s, x, y, w in chapter_links().get(ch, [])[:1]:
        o.append(f"REACHES: {title(x)} to {title(y)}, score {s:.0f}, sharing " + ", ".join(tag(n) for n in w[:4]))
    e = easiest_verse(ch)
    if e:
        ws = verse_info()[e][1]
        if len(ws) <= 16:
            o.append(f"START WITH: {title(e)} " + " ".join(strip_accents(w.text) for w in ws) + " / " + " ".join(say_word(w) for w in ws))
    return o


def render():
    out, last = [], None
    for ch in chapters():
        b = ch.split(".")[0]
        if b != last:
            cs = [c for c in chapters() if c.startswith(b + ".")]
            out.append(f"### {TITLE[b]}")
            out.append("EASIEST FIRST: " + ", ".join(c.split(".")[1] for c in sorted(cs, key=easiest().get)))
            last = b
        out += page(ch)
    return out


if __name__ == "__main__":
    r = render()
    print(len(" ".join(r).split()), "words")
    for h in ("#### Genesis 1", "#### Ezekiel 1", "#### Daniel 7", "#### Psalms 117"):
        i = r.index(h)
        print("\n".join(r[i:i + 13]), "\n")
    print("easiest", sorted(easiest(), key=easiest().get)[:25])
