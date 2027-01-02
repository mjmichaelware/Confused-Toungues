"""Two verses in, the shortest provable road between them out. At most one verse in the middle, or no bridge at all."""
import collections, functools, math, random
from corpus import macula, parts, strongs, verses, one_number
from evidence import greek_form
from linkpages import g_tag
from linking import names, sets
from texts import NT, greek, title, verse_text
from translation import GREEK_SMALL, NUMERALS
from wordpages import tag

FLOOR = 24.0   # bits a step needs; below this, shuffled text gives links just as strong
COMMON = 400   # a word in more verses than this proves nothing


@functools.cache
def tokens():
    """verse -> the tokens that can prove a link: H numbers and, for both Testaments, G numbers."""
    out = {r: {f"H{x}" for x in s} for (r, _), s in zip(verses(), sets())}
    for r in macula():
        if r["gs"] and r["gs"] not in GREEK_SMALL | NUMERALS and not r["morph"].startswith("Np"):
            out[r["ref"]].add("G" + r["gs"])
    for g in greek():
        n = one_number().get(str(g.n), str(g.n))
        if n not in GREEK_SMALL | NUMERALS and not greek_form(int(n))[:1].isupper():
            out.setdefault(g.ref, set()).add(f"G{n}")
    return out


@functools.cache
def in_order():
    """verse -> its Greek words in order, small words and numbers left out"""
    out = {}
    for r in macula():
        if r["gs"] and r["gs"] not in GREEK_SMALL | NUMERALS:
            out.setdefault(r["ref"], []).append(int(r["gs"]))
    for g in greek():
        n = one_number().get(str(g.n), str(g.n))
        if n not in GREEK_SMALL | NUMERALS:
            out.setdefault(g.ref, []).append(int(n))
    return out


def same_run(a, b, least=4, most=3):
    """The longest run of words two verses share in order, and the verses that hold it. None when it is short or stands in more places than this."""
    def runs(words):
        return {tuple(words[i:i + k]) for k in range(least, len(words) + 1) for i in range(len(words) - k + 1)}
    for run in sorted(runs(in_order().get(a, [])) & runs(in_order().get(b, [])), key=lambda r: (-len(r), r)):
        held = [v for v, words in in_order().items() if run in {tuple(words[i:i + len(run)]) for i in range(len(words) - len(run) + 1)}]
        if len(held) <= most:
            return run, held
    return None


def side(ref):
    return "new" if ref.split(".")[0] in NT else "old"


@functools.cache
def index():
    """(side, token) -> verses"""
    out = collections.defaultdict(set)
    for r, s in tokens().items():
        for t in s:
            out[side(r), t].add(r)
    return out


@functools.cache
def size():
    return collections.Counter(side(r) for r in tokens())


def bits(token, a_side, b_side):
    """How surprising it is that one verse on each side both hold this token."""
    a, b = len(index()[a_side, token]), len(index()[b_side, token])
    return 0 if not a or not b or max(a, b) > COMMON else math.log2(size()[a_side] / a) + math.log2(size()[b_side] / b)


def step(a, b):
    """(score, proof tokens). Hebrew proves links inside the Hebrew Bible; Greek proves every link that touches the New Testament."""
    sa, sb = side(a), side(b)
    letter = "H" if sa == sb == "old" else "G"
    got = sorted(((bits(t, sa, sb), t) for t in tokens()[a] & tokens()[b] if t[0] == letter), reverse=True)
    got = [(w, t) for w, t in got if w > 0]
    return sum(w for w, _ in got), [t for _, t in got]


def near(a):
    """Verses sharing any usable token with a."""
    out = set()
    for t in tokens()[a]:
        for s in ("old", "new"):
            if (t[0] == "G" or s == "old") and bits(t, side(a), s):
                out |= index()[s, t]
    return out - {a}


def bridge(a, b):
    """('direct', ...) or ('by way of', middle, ...) or None. A road is as strong as its weakest step."""
    s, p = step(a, b)
    best = None
    for m in sorted((near(a) & near(b)) - {a, b}):
        x, px = step(a, m)
        y, py = step(m, b)
        if len(px) > 1 and len(py) > 1 and (best is None or min(x, y) > best[0]):
            best = (min(x, y), m, x, px, y, py)
    direct = (s, p) if s >= FLOOR and len(p) > 1 else None
    middle = best if best and best[0] >= FLOOR else None
    return direct, middle


def name(t):
    return tag(int(t[1:])) if t[0] == "H" else g_tag(int(t[1:]))


def entry(i, a, b, why):
    direct, middle = bridge(a, b)
    o = [f"#### BR-{i:02d} {title(a)} and {title(b)}", f"WHY ASK: {why}", f"FROM: {verse_text(a)[1]}", f"TO: {verse_text(b)[1]}"]
    if direct:
        o.append(f"DIRECT: {direct[0]:.0f} bits; proof " + ", ".join(name(t) for t in direct[1][:6]))
    if middle:
        _, m, x, px, y, py = middle
        o.append(f"BY WAY OF {title(m)}: {x:.0f} bits by {', '.join(name(t) for t in px[:4])}; then {y:.0f} bits by {', '.join(name(t) for t in py[:4])}")
        o.append(f"THE MIDDLE VERSE: {verse_text(m)[1]}")
    run = same_run(a, b)
    if run:
        o.append(f"THE SAME WORDS IN THE SAME ORDER: {', '.join(g_tag(n) for n in run[0])}; only in {' and '.join(title(v) for v in run[1])}")
    if not direct and not middle:
        s, p = step(a, b)
        plain = sorted(t for t in tokens()[a] & tokens()[b] if t not in p and t[0] == ("H" if side(a) == side(b) == "old" else "G"))
        o.append(("NO BRIDGE BY RARE WORDS ALONE. SHARED: " if run else "NO STRUCTURAL BRIDGE. SHARED: ") + (", ".join(f"{name(t)} {bits(t, side(a), side(b)):.0f} bits" for t in p) or "no telling word")
                 + ("; too common to prove anything: " + ", ".join(name(t) for t in plain[:5]) if plain else ""))
    return o


ASKED = [
    ("Gen.3.16", "Gen.4.7", "a wife's longing and sin at the door use one sentence"),
    ("Rom.3.28", "Jas.2.24", "quoted as the plainest contradiction in the New Testament"),
    ("Exod.20.5", "Ezek.18.20", "children pay for their fathers, or they do not"),
    ("Prov.26.4", "Prov.26.5", "answer a fool, do not answer a fool"),
    ("Isa.45.7", "1John.1.5", "God makes darkness; in God is no darkness"),
    ("Exod.33.11", "Exod.33.20", "Moses speaks face to face; no one can see that face"),
    ("Exod.33.20", "John.1.18", "no one sees God and lives; no one has seen God"),
    ("2Sam.24.1", "1Chr.21.1", "one census, two movers"),
    ("Gen.1.1", "John.1.1", "two beginnings"),
    ("Ezek.1.26", "Rev.4.3", "two thrones with colored stone"),
    ("Ezek.1.10", "Rev.4.7", "four faces, four creatures"),
    ("Dan.7.13", "Rev.1.13", "one like a human being"),
    ("Isa.6.3", "Rev.4.8", "holy, holy, holy"),
    ("Exod.12.13", "Rev.7.14", "blood that marks a door and blood that washes"),
    ("Gen.11.9", "Acts.2.6", "speech scattered and speech understood"),
    ("Num.21.9", "John.3.14", "a snake on a pole"),
    ("Eccl.1.2", "Phil.4.13", "all is breath; I can do all things"),
    ("Joel.4.10", "Isa.2.4", "plowshares into swords; swords into plowshares"),
    ("Lev.19.18", "Matt.5.44", "love your neighbor; love your enemies"),
    ("Hos.6.6", "Lev.1.9", "loyal love and not sacrifice; the sacrifice that pleases"),
    ("Ps.22.2", "Ps.22.25", "why have you left me; he did not hide his face"),
    ("Gen.2.17", "Gen.5.5", "on that day you will die; he lived 930 years"),
    ("Matt.10.34", "John.14.27", "not peace but a sword; my peace I give you"),
    ("Jonah.3.10", "Num.23.19", "God changed his mind; God is not a man, that he should"),
    ("1Sam.15.11", "1Sam.15.29", "God is sorry; God is not one to be sorry"),
    ("Job.1.21", "1Tim.6.7", "naked in, naked out"),
    ("Jer.31.33", "2Cor.3.3", "writing on the heart"),
    ("Gen.28.12", "John.1.51", "the ladder"),
    ("Song.8.6", "1Cor.13.8", "love as strong as death; love never fails"),
    ("Esth.4.14", "Lev.11.10", "a test that should fail: two verses with nothing to say to each other"),
]


def luck(pairs=600, seed=1):
    """How many random verse pairs get a bridge anyway."""
    rng, refs = random.Random(seed), sorted(tokens())
    got = [bridge(*rng.sample(refs, 2)) for _ in range(pairs)]
    return pairs, sum(bool(d or m) for d, m in got)


def render():
    return [x for i, q in enumerate(ASKED, 1) for x in entry(i, *q)]


if __name__ == "__main__":
    r = render()
    print(len(" ".join(r).split()), "words")
    print("\n".join(x for x in r if x[:4] not in ("FROM", "TO: ", "WHY ", "THE ")))
