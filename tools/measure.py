"""Recompute every headline number in the book. Usage: CT_DATA=<sources> python3 tools/measure.py > book/measured.json"""
import collections, json, math, multiprocessing, statistics
from corpus import ATNAH, NAMES, POETIC, contents, crossrefs, macula, parts, strongs, verses
from linking import names, score, sets, trial
from translation import loss

C = collections.Counter
CUTS, TRIALS = (20, 30, 40, 50, 60), 20


def size():
    V, n = verses(), 31102
    lem = C(x for _, ws in V for w in ws for x, _, _ in parts(w) if x)
    k = len(V)
    levels, side, tiles = [], math.ceil(n / 256), 0
    while True:
        t = side * (side + 1) // 2
        levels.append(t); tiles += t
        if side == 1: break
        side = math.ceil(side / 2)
    return dict(verses=k, words=sum(len(w) for _, w in V), lemmas=len(lem), once=sum(v == 1 for v in lem.values()),
                bible_verses=n, bible_pairs=n * (n - 1) // 2, hebrew_pairs=k * (k - 1) // 2, tiles=tiles, tile_levels=levels,
                pairs_per_4k_pixel=round(n * (n - 1) / 2 / (3840 * 2160), 1))


def coverage():
    """Share of running content words, and of whole verses, covered by the N most common lemmas."""
    tok = C(x for c in contents() for x in c)
    nm, total, run = names(), sum(tok.values()), 0
    order = [x for x, _ in tok.most_common() if x not in nm]
    plain = sum(v for x, v in tok.items() if x not in nm)
    out, known = {}, set()
    for i, x in enumerate(order, 1):
        run += tok[x]; known.add(x)
        if i in (50, 100, 200, 300, 500, 750, 1000, 1500, 2000, 3000):
            whole = sum(all(y in known or y in nm for y in c) for c in contents())
            out[i] = dict(words=round(100 * run / plain, 1), verses=round(100 * whole / len(contents()), 1))
    return dict(total=total, names=len(nm), plain_lemmas=len(order), table=out)


def accents():
    pr = [ws for i, ws in verses() if i.split(".")[0] not in POETIC]
    hits, band, at = C(), collections.defaultdict(lambda: [0, 0]), []
    for ws in pr:
        k = [i for i, w in enumerate(ws) if ATNAH in w.text]
        hits[len(k)] += 1
        b = "1-5" if len(ws) < 6 else "6-9" if len(ws) < 10 else "10+"
        band[b][0] += 1; band[b][1] += len(k) == 1
        if len(k) == 1: at.append((k[0] + 1) / len(ws))
    signs = C(ch for _, ws in verses() for w in ws for ch in w.text if "\u0591" <= ch <= "\u05AE")
    return dict(prose_verses=len(pr), one_atnah=hits[1], percent=round(100 * hits[1] / len(pr), 1),
                bands={b: [n, round(100 * h / n, 1)] for b, (n, h) in band.items()}, mean_split=round(statistics.mean(at), 3),
                signs={f"U+{ord(k):04X}": v for k, v in signs.most_common()})


def mirrors():
    def pat(seqs):
        k = C()
        for s in seqs:
            pos = collections.defaultdict(list)
            for i, x in enumerate(s): pos[x].append(i)
            tw = sorted(p for p in pos.values() if len(p) == 2)
            for i, a in enumerate(tw):
                for b in tw[i + 1:]:
                    k["ABBA" if b[1] < a[1] else "ABAB" if b[0] < a[1] else "AABB"] += 1
        return dict(k, mirror_percent=round(100 * k["ABBA"] / (k["ABBA"] + k["ABAB"]), 1))
    ch = collections.OrderedDict()
    for (i, _), c in zip(verses(), contents()): ch.setdefault(i.rsplit(".", 1)[0], []).extend(c)
    return dict(verse=pat(contents()), chapter=pat(ch.values()))


def links():
    out = {}
    for label, nm in (("with_names", True), ("no_names", False)):
        _, cnt, s = score(sets(nm))
        real = [int((cnt >= k).sum()) for k in (1, 2, 3, 4)] + [int((s >= c).sum()) for c in CUTS]
        d = dict(columns=["share>=1", "share>=2", "share>=3", "share>=4"] + [f"score>={c}" for c in CUTS], real=real)
        for base, within in (("whole_text", False), ("inside_book", True)):
            with multiprocessing.Pool() as p:
                rows = p.map(trial, [(seed, within, nm, CUTS) for seed in range(TRIALS)])
            d[base] = [[min(c), round(statistics.mean(c), 1), max(c)] for c in zip(*rows)]
        out[label] = d
    return dict(out, trials=TRIALS)


def openbible():
    X, uniq = crossrefs(), set()
    isot = set(NAMES).__contains__
    for a in X: uniq.add(tuple(sorted((a[:3], a[3:6]))))
    return dict(directed=len(X), pairs=len(uniq), cross_testament=sum(isot(a[0]) != isot(b[0]) for a, b in uniq),
                ezekiel_revelation=sum({a[0], b[0]} == {"Ezekiel", "Revelation"} for a, b in uniq) or
                sum({a[0][:5], b[0][:5]} == {"Ezeki", "Revel"} for a, b in uniq))


def stems():
    return C(r["stem"] for r in macula() if r["stem"] and r["lang"] == "H" and "unknown" not in r["stem"]).most_common()


def probes():
    out = {}
    for n in (6763, 8669, 2617, 1288):
        refs = [i for i, ws in verses() for w in ws for x, _, _ in parts(w) if x == n]
        out[f"H{n}"] = dict(count=len(refs), books=dict(C(r.split(".")[0] for r in refs).most_common()), first=refs[0])
    return out


if __name__ == "__main__":
    print(json.dumps(dict(size=size(), coverage=coverage(), accents=accents(), mirrors=mirrors(), links=links(), openbible=openbible(),
                          stems=stems(), probes=probes(), translation=loss()), indent=1, ensure_ascii=False))
