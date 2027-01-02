"""Merges, look-alikes, mirrors, word-by-word readings and the verb forms the Bible really writes."""
import collections, functools, math, random
from corpus import macula, parts, strip_accents, strongs, verses
from evidence import HSTEM, SHAPE, behind, greek_form, uses, _links
from linking import names
from say import say
from texts import english_ref, kjv, rows, title
from translation import GREEK_SMALL, aligned, entropy
from wordpages import TWINS, consonants, gloss, rank, ranked, spelled, tag

C = collections.Counter


def merges(pairs, label, top, least):
    """Words of another language that stand for several Hebrew words, most information lost first."""
    by = collections.defaultdict(C)
    for h, g in pairs:
        if g:
            by[g][h] += 1
    rows_ = []
    for g, c in by.items():
        t = sum(c.values())
        big = [(h, k) for h, k in c.most_common(5) if k >= max(2, .05 * t) and h in strongs()]
        if t >= least and len(big) > 1:
            rows_.append((entropy(c) * t, g, t, entropy(c), big))
    rows_.sort(key=lambda r: (-r[0], str(r[1])))
    return [f"- {label(g)} {t}; {e:.1f} bits lost each time; " + ", ".join(f"{tag(h)} {100 * k / t:.0f}%" for h, k in big) for _, g, t, e, big in rows_[:top]]


def look_alikes(top=300):
    """Pairs among the 1,500 commonest words that a beginner will mix up."""
    seen, out = set(), []
    for n in ranked()[:1500]:
        k = consonants(strongs()[n]["word"])
        for x in spelled()[k]:
            if x > 0 and x != n and rank()[x] <= 1500:
                seen.add((min(n, x, key=rank().get), max(n, x, key=rank().get), "vowels only"))
        for i, c in enumerate(k):
            for t in TWINS:
                if c in t:
                    d = t.replace(c, "")
                    for x in spelled().get(k[:i] + d + k[i + 1:], []):
                        if rank()[x] <= 1500:
                            seen.add((min(n, x, key=rank().get), max(n, x, key=rank().get), " against ".join(sorted((c, d)))))
    for a, b, why in sorted(seen, key=lambda s: (rank()[s[1]], rank()[s[0]], s[2]))[:top]:
        out.append(f"- {tag(a)} and {tag(b)}; differ by {why}")
    return list(dict.fromkeys(out))


def nested(seq, mirrored):
    """Longest run of different words that comes back in reverse order (or in the same order), over every way to pair a word's places."""
    if not mirrored:
        return max((steps(seq, cut) for cut in range(1, len(seq))), key=len, default=[])

    def longest(used, low, high):
        best = []
        for i in range(low, high):
            if seq[i] not in used:
                for j in range(high - 1, i, -1):
                    if seq[j] == seq[i]:  # the widest pair leaves the most room inside
                        rest = longest(used | {seq[i]}, i + 1, j)
                        best = max(best, [seq[i]] + rest, key=len)
                        break
        return best
    return longest(frozenset(), 0, len(seq))


def steps(seq, cut):
    """Longest run of different words that stands in one order both before and after this place."""
    def longest(used, i, j):
        best = []
        for p in range(i, cut):
            if seq[p] not in used:
                for q in range(j, len(seq)):
                    if seq[q] == seq[p]:
                        rest = longest(used | {seq[p]}, p + 1, q + 1)
                        if len(rest) + 1 > len(best):
                            best = [seq[p]] + rest
                        break
        return best
    return longest(frozenset(), 0, cut)


@functools.cache
def verse_runs():
    skip = names()
    return [(r, [n for w in ws for n, m, _ in parts(w) if n and m[:1] in "NVA" and n not in skip]) for r, ws in verses()]


def mirror_counts(seed=None):
    """(verses with a three-deep mirror, verses with a three-long repeat in the same order)"""
    rng, m, p = random.Random(seed), 0, 0
    for _, s in verse_runs():
        if seed is not None:
            s = rng.sample(s, len(s))
        if len(s) - len(set(s)) >= 3:
            m += len(nested(s, True)) >= 3
            p += len(nested(s, False)) >= 3
    return m, p


def mirrors(top=110):
    got = [(len(x), r, x) for r, s in verse_runs() if len(s) - len(set(s)) >= 3 and len(x := nested(s, True)) >= 3]
    got.sort(key=lambda g: (-g[0], [a for a, _ in verse_runs()].index(g[1])) if g[0] > 3 else (-g[0], len(dict(verse_runs())[g[1]])))
    return [f"- {title(r)}; {k} deep; " + " ".join(tag(x) for x in w) + " | " + " ".join(strongs()[x]["word"] for x in reversed(w)) for k, r, w in got[:top]]


READ = [("Creation", "Gen", 1, 1, 5), ("The image", "Gen", 1, 26, 28), ("Breath and dust", "Gen", 2, 7, 7), ("The side", "Gen", 2, 18, 25),
        ("The snake", "Gen", 3, 1, 13), ("Longing and rule", "Gen", 3, 16, 16), ("Sin at the door", "Gen", 4, 6, 10), ("One language", "Gen", 11, 1, 9),
        ("The binding", "Gen", 22, 1, 3), ("The name", "Exod", 3, 13, 15), ("The ten words", "Exod", 20, 1, 17), ("Hear", "Deut", 6, 4, 9),
        ("The blessing", "Num", 6, 24, 26), ("The bronze sea", "1Kgs", 7, 23, 26), ("A thin silence", "1Kgs", 19, 11, 13), ("Why have you left me", "Ps", 22, 2, 6),
        ("The shepherd", "Ps", 23, 1, 6), ("Holy", "Isa", 6, 1, 8), ("The sign", "Isa", 7, 14, 16), ("The morning star", "Isa", 14, 12, 15),
        ("The servant", "Isa", 53, 1, 12), ("The storm", "Ezek", 1, 4, 6), ("The wheels", "Ezek", 1, 15, 21), ("The throne", "Ezek", 1, 26, 28),
        ("The bones", "Ezek", 37, 1, 11), ("The letter to the exiles", "Jer", 29, 10, 13), ("What is required", "Mic", 6, 8, 8), ("The fish", "Jonah", 2, 1, 3),
        ("Breath of breaths", "Eccl", 1, 2, 9), ("A time", "Eccl", 3, 1, 8), ("The woman of strength", "Prov", 31, 10, 12), ("Where you go", "Ruth", 1, 16, 17)]


def readings():
    """Every written word of the chosen passages: Hebrew, sound, meaning in this place, and the shape of each verb."""
    out = []
    for name, b, c, v1, v2 in READ:
        out.append(f"#### {name}, {title(f'{b}.{c}.{v1}')}" + (f" to {v2}" if v2 > v1 else ""))
        for v in range(v1, v2 + 1):
            ref, ws = f"{b}.{c}.{v}", collections.OrderedDict()
            for r in rows()[ref]:
                ws.setdefault(r["word"], []).append(r)
            bits = []
            for ps in ws.values():
                h = "".join(p["text"] for p in ps)
                g = " ".join(x for p in ps if (x := p["gloss"].replace("(et)", "").replace("(dm)", "").replace("[", "").replace("]", "").strip()))
                vb = next((f" {p['stem']} {SHAPE.get(p['morph'][2:3], '')}".rstrip() for p in ps if p["cls"] == "verb" and p["stem"]), "")
                bits.append(f"{strip_accents(h)} {say(h, any(p['morph'][:1] == 'V' and p['morph'][2:3] == 'p' for p in ps))} = {g or 'object marker'}" + (f" ({vb.strip()})" if vb else ""))
            out.append(f"- {v}. " + " / ".join(bits))
            out.append("KJV: " + kjv()[english_ref(ref)])
    return out


MODELS = [8104, 3789, 5307, 3772, 2142, 6485, 559, 398, 5414, 3947, 3318, 3427, 3045, 3205, 3381, 3467, 935, 6965, 7725, 4191, 7200, 6213, 1129, 5927, 1961,
          7971, 8085, 4672, 7121, 3372, 1696, 6680, 1288, 1984, 6942, 5221, 5046, 2421, 5437, 2490]
WHO = ["3ms", "3fs", "2ms", "2fs", "1cs", "3cp", "3mp", "3fp", "2mp", "2fp", "1cp", "ms", "fs", "mp", "fp", "msa", "fsa", "mpa", "fpa", ""]


def verb_forms():
    """For each model verb, the commonest attested form of every stem, shape and person. Nothing is filled in by rule."""
    got = collections.defaultdict(lambda: collections.defaultdict(C))
    for _, ws in verses():
        for w in ws:
            bits, ps = w.text.split("/"), list(parts(w))
            for i, (n, m, lang) in enumerate(ps):
                if n in MODELS and lang == "H" and m[:1] == "V" and i == len(ps) - 1 and i < len(bits):
                    got[n][m[1:3]][m[3:], strip_accents(bits[i]), say(bits[i], m[2] == "p")] += 1
    out = []
    for n in MODELS:
        out.append(f"#### {tag(n)}")
        for (st, sh), c in sorted(((k, c) for k, c in got[n].items()), key=lambda x: (-sum(x[1].values()), x[0])):
            if sum(c.values()) < 6:
                continue
            best = {}
            for (who, f, s), k in c.most_common():
                best.setdefault(who, (f, s, k))
            cells = [f"{w or 'form'} {best[w][0]} {best[w][1]}" for w in sorted(best, key=lambda w: WHO.index(w) if w in WHO else 50)][:9]
            out.append(f"- {HSTEM.get(st, st)} {SHAPE.get(sh, sh)} {sum(c.values())}: " + ", ".join(cells))
    return out


def render():
    m, p = mirror_counts()
    fake = [mirror_counts(k) for k in range(5)]
    out = ["### Word-by-word readings"] + readings()
    out += ["### Verb forms the Bible really writes", "RULE: only forms found in the text with no ending attached; a missing person means the Bible never writes it"] + verb_forms()
    out += ["### Greek words that stand for several Hebrew words"] + merges(((h, int(g)) for h, g, _ in aligned() if g), lambda g: greek_form(g), 330, 15)
    out += ["### English study glosses that stand for several Hebrew words"] + merges(((h, e) for h, _, e in aligned() if " " not in e), lambda e: f'"{e}"', 260, 15)
    out += ["### Words a beginner mixes up"] + look_alikes()
    out += ["### Mirrors inside one verse",
            f"COUNT: {m} verses turn three or more words around in reverse order; {p} repeat three or more in the same order; the same verses with their words shuffled give {sum(a for a, _ in fake) / 5:.0f} and {sum(b for _, b in fake) / 5:.0f}"] + mirrors()
    return out


if __name__ == "__main__":
    r = render()
    sec, n = None, C()
    for x in r:
        sec = x if x.startswith("### ") else sec
        n[sec] += len(x.split())
    print(n)
    for h in n:
        i = r.index(h)
        print("\n".join(r[i:i + 6]), "\n")
