"""What a translation splits and what it merges, measured word by word from the MACULA alignment."""
import collections, functools, math, re
from corpus import macula

C = collections.Counter
GREEK_SMALL = {"3588", "2532", "1161", "1722", "1519", "1537", "846", "3739", "1909", "575", "4314", "2596", "3756", "3361", "1063",
               "3754", "1487", "1510", "3326", "1223", "5259", "4012", "5613", "2443", "302", "1473", "4771", "3956", "1438", "3778", ""}
NUMERALS = {"1417", "5140", "5064", "4002", "1803", "2033", "3638", "1767", "1176", "1427", "1501", "5144", "5062", "4004", "1835", "1440", "3589", "1540",
            "1250", "5145", "5071", "4001", "1812", "5507", "5505", "3461", "4413", "1208", "5154", "5067", "3991", "1623", "1442", "3590", "1766", "1182",
            "1520", "1733", "1180", "1178", "3783", "1367", "5153", "4000"}  # number words link lists, not thoughts
ENGLISH_SMALL = set("""the a an of to and his my your their her our its he she i they you it we will has had have having was were is are be been being
shall may let in with from not by for on at as do does did would should could must might who whom which that this these those them him me us one ones thing things
yourself himself themselves myself itself herself yourselves ourselves am said""".split())


def plain(gloss):
    """'he had blessed' -> 'blessed'. Empty when only small words remain."""
    g = re.sub(r"\[.*?\]|\(.*?\)|[^a-z\- ]", " ", gloss)
    return " ".join(w for w in g.split() if w not in ENGLISH_SMALL)


@functools.cache
def aligned():
    """(hebrew number, greek strong or '', english or '') for Hebrew nouns, verbs and adjectives that are not names."""
    return [(r["n"], r["gs"] if r["gs"] not in GREEK_SMALL else "", plain(r["gloss"])) for r in macula()
            if r["pos"] in ("noun", "verb", "adjective") and not r["morph"].startswith("Np")]


def entropy(counter):
    n = sum(counter.values())
    return -sum(v / n * math.log2(v / n) for v in counter.values() if v)


def _side(pairs):
    h, t, j = C(a for a, _ in pairs), C(b for _, b in pairs), C(pairs)
    hh, ht, hj = entropy(h), entropy(t), entropy(j)
    by = collections.defaultdict(C)
    for a, b in pairs: by[b][a] += 1
    merged = sum(len([v for v in c.values() if v >= 3]) >= 2 for c in by.values())
    right = sum(c.most_common(1)[0][1] for c in by.values())
    return dict(words=len(pairs), hebrew_lemmas=len(h), target_words=len(t), hebrew_bits=round(hh, 2), kept_bits=round(hh + ht - hj, 2),
                lost_bits=round(hj - ht, 2), lost_percent=round(100 * (hj - ht) / hh, 1), best_guess_percent=round(100 * right / len(pairs), 1),
                targets_serving_2_or_more_hebrew=merged)


def loss():
    A = aligned()
    return dict(greek=_side([(a, b) for a, b, _ in A if b]), english=_side([(a, c) for a, _, c in A if c]), content_words=len(A))
