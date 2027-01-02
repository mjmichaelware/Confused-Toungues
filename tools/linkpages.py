"""Verse links: inside the Hebrew Bible by shared rare Hebrew words, and across to the New Testament by shared Greek words."""
import collections, functools, math, random
import numpy as np
from corpus import BOOKS, NAMES, crossrefs, macula, strongs, verses, one_number
from evidence import greek_form, greek_words
from linking import names, score, sets, weight
from texts import NT, NT_NAMES, english_ref, greek, title, verse_text, TITLE
from translation import GREEK_SMALL, NUMERALS
from wordpages import rank, tag

TOP_HEBREW, TOP_GREEK = 1100, 500


@functools.cache
def listed():
    """Pairs in the public cross-reference list, as English-numbered ids, both directions folded together."""
    code = dict(zip(list(NAMES) + list(NT_NAMES), list(BOOKS) + list(NT)))
    out = set()
    for b, c, v, B, CC, V, W in crossrefs():
        if b in code and B in code:
            for k in range(V, min(max(V, W or V), V + 40) + 1):
                out.add(frozenset((f"{code[b]}.{c}.{v}", f"{code[B]}.{CC}.{k}")))
    return out


def known(a, b):
    f = lambda r: r if r.split(".")[0] in NT else english_ref(r)
    return frozenset((f(a), f(b))) in listed()


@functools.cache
def hebrew():
    """[(score, a, b, shared numbers)] strongest first, two or more rare words, no names, not neighbours in one chapter."""
    ss = sets()
    keys, cnt, sc = score(ss)
    refs, n, out = [r for r, _ in verses()], len(ss), []
    for i in np.argsort(-sc, kind="stable"):
        if cnt[i] < 2:
            continue
        a, b = divmod(int(keys[i]), n)
        if refs[a].rsplit(".", 1)[0] == refs[b].rsplit(".", 1)[0]:
            continue
        out.append((float(sc[i]), refs[a], refs[b], sorted(ss[a] & ss[b], key=lambda x: -rank().get(x, 9999))))
        if len(out) == 20000:
            break
    return out


@functools.cache
def greek_sides():
    """(Old Testament verse -> Greek numbers behind its Hebrew, New Testament verse -> its Greek numbers), no small words, no names."""
    old, new = collections.defaultdict(set), collections.defaultdict(set)
    for r in macula():
        if r["gs"] and r["gs"] not in GREEK_SMALL | NUMERALS and not r["morph"].startswith("Np"):
            old[r["ref"]].add(int(r["gs"]))
    for g in greek():
        n = one_number().get(str(g.n), str(g.n))
        if n not in GREEK_SMALL | NUMERALS and not greek_form(int(n))[:1].isupper():
            new[g.ref].add(int(n))
    return old, new


def across(new=None):
    """[(score, old verse, new verse, shared Greek numbers)]. Each side weighs a word by how rare it is on that side."""
    old = greek_sides()[0]
    new = new or greek_sides()[1]
    a, b = collections.defaultdict(list), collections.defaultdict(list)
    for r, s in old.items():
        for x in s:
            a[x].append(r)
    for r, s in new.items():
        for x in s:
            b[x].append(r)
    hit = collections.defaultdict(list)
    for x in a.keys() & b.keys():
        if len(a[x]) <= 300 and len(b[x]) <= 150:
            w = math.log2(len(old) / len(a[x])) + math.log2(len(new) / len(b[x]))
            for p in a[x]:
                for q in b[x]:
                    hit[p, q].append((w, x))
    out = [(sum(w for w, _ in v), p, q, [x for _, x in sorted(v, reverse=True)]) for (p, q), v in hit.items() if len(v) >= 2]
    return sorted(out, key=lambda t: (-t[0], t[1], t[2]))


def shuffled(seed):
    """New Testament verses with their Greek words dealt again inside each book: the chance baseline for across()."""
    rng, out = random.Random(seed), {}
    for b in NT:
        rs = [r for r in greek_sides()[1] if r.startswith(b + ".")]
        pool = [x for r in rs for x in sorted(greek_sides()[1][r])]
        rng.shuffle(pool)
        it = iter(pool)
        for r in rs:
            out[r] = {next(it) for _ in greek_sides()[1][r]}
    return out


def baseline(cuts=(35, 40, 45, 50, 60, 70), runs=3):
    """{cut: (real links, mean links after shuffling)}"""
    real = [s for s, *_ in across()]
    fake = [[s for s, *_ in across(shuffled(k))] for k in range(runs)]
    return {c: (sum(s >= c for s in real), sum(sum(s >= c for s in f) for f in fake) / runs) for c in cuts}


def thin(rows, per, top):
    """At most `per` links from any one verse, so one list of names or gifts cannot fill the table."""
    seen, out = collections.Counter(), []
    for r in rows:
        if max(seen[r[1]], seen[r[2]]) < per:
            seen[r[1]] += 1
            seen[r[2]] += 1
            out.append(r)
        if len(out) == top:
            break
    return out


def parallel(s, a, b):
    """Two tellings of one thing share most of their words; an echo shares a few rare ones."""
    ss = index()
    return len(ss[a] & ss[b]) / max(1, min(len(ss[a]), len(ss[b])))


@functools.cache
def index():
    return dict(zip([r for r, _ in verses()], sets()))


def render():
    out = ["### Hebrew to Hebrew"]
    rows = thin(hebrew(), 2, TOP_HEBREW)
    new = sum(not known(a, b) for _, a, b, _ in rows)
    out.append(f"COUNT: {len(rows):,} strongest links, at most two from any verse; {new:,} of them are not in the public cross-reference list")
    for i, (s, a, b, w) in enumerate(rows, 1):
        p = parallel(s, a, b)
        sort = "same passage told twice" if p >= .6 else "shared phrase" if p >= .35 else "echo"
        out.append(f"- L-{i:04d} {title(a)} = {title(b)}; {s:.0f} bits; {sort}; {'listed' if known(a, b) else 'not listed'}; " + ", ".join(tag(x) for x in w[:5]) + (f" and {len(w) - 5} more" if len(w) > 5 else ""))
    out.append("### Hebrew Bible to New Testament, through Greek")
    rows = thin(across(), 3, TOP_GREEK)
    new = sum(not known(a, b) for _, a, b, _ in rows)
    out.append(f"COUNT: {len(rows):,} strongest links, at most three from any verse; {new:,} of them are not in the public cross-reference list")
    for i, (s, a, b, w) in enumerate(rows, 1):
        out.append(f"- N-{i:04d} {title(a)} = {title(b)}; {s:.0f} bits; {'listed' if known(a, b) else 'not listed'}; " + ", ".join(g_tag(x) for x in w[:5]) + (f" and {len(w) - 5} more" if len(w) > 5 else ""))
    return out


def g_tag(x):
    w = greek_words().get(x)
    g = next((k for k, _ in w[2].most_common() if k), "") if w else ""
    return greek_form(x) + (f" ({g.lower()})" if g else "")


if __name__ == "__main__":
    r = render()
    print(len(" ".join(r).split()), "words")
    i = r.index("### Hebrew Bible to New Testament, through Greek")
    print("\n".join(r[:14] + r[700:706] + r[i - 4:i + 16] + r[-8:]))
    for b in ("Rev", "John"):
        c = collections.Counter(a.split(".")[0] for s, a, q, _ in across()[:20000] if q.startswith(b + "."))
        print(b, c.most_common(8))
