"""The first hundred verses: real ones, each adding as little as possible to what you have met."""
import collections
from corpus import strip_accents
from texts import english_ref, kjv, title
from wordpages import rank, ranked, say_word, tag, verse_info, wid

START = 120  # the commonest words are met in the lessons
MOST_PER_BOOK = 9
CENSUS = {3967, 505, 6242, 6240, 7970, 705, 2572, 8346, 7657, 8084, 8673}  # hundred, thousand, twenty and the like


def pool():
    out, rk = [], rank()
    for ref, (ns, ws, strange) in verse_info().items():
        if 4 <= len(ws) <= 11 and ns and not CENSUS & set(ns) and all(n in rk and rk[n] <= 800 for n in ns):
            if strange <= 1 and all(w.morph[:1] == "H" for w in ws):
                out.append((ref, set(ns), ws))
    return out


def choose(many=100):
    met, out, per, chapters, texts = set(ranked()[:START]), [], collections.Counter(), set(), set()
    left, rk = pool(), rank()
    while len(out) < many:
        best = None
        for ref, ns, ws in left:
            b, c, _ = ref.split(".")
            bare = " ".join(w.text for w in ws)
            new = ns - met
            if per[b] >= MOST_PER_BOOK or (b, c) in chapters or bare in texts or len(new) > 4 or (out and not new and len(out) > 8):
                continue
            s = (len(new) if new else 1.5, sum(rk[n] for n in new) / max(1, len(new)) // 40, len(ws), ref)
            if best is None or s < best[0]:
                best = (s, ref, new, ws)
        if not best:
            break
        _, ref, new, ws = best
        met |= new
        b, c, _ = ref.split(".")
        per[b] += 1
        chapters.add((b, c))
        texts.add(" ".join(w.text for w in ws))
        out.append((ref, sorted(new, key=rk.get), ws))
    return out


def render():
    got = choose()
    o = ["## The first hundred verses, easiest first",
         f"HOW THEY WERE CHOSEN: by code. You are taken to know the {START} commonest words. Each verse brings as few new words as it can, is 4 to 11 words long, and comes from a chapter not used before",
         "HOW TO USE: read the Hebrew aloud, then the sound line, then guess, then look at the English"]
    for k, (ref, new, ws) in enumerate(got, 1):
        er = english_ref(ref)
        o += [f"#### GR-{k:03d} {title(ref)}" + (f", {title(er)} in English Bibles" if er != ref else ""),
              "READ: " + strip_accents(" ".join(w.text.replace("/", "") for w in ws)), "SOUND: " + " ".join(say_word(w) for w in ws),
              "NEW: " + ("; ".join(f"{wid(n)} {tag(n)}" for n in new) or "nothing"), "KJV: " + kjv()[er]]
    return o


if __name__ == "__main__":
    r = render()
    print(len(" ".join(r).split()), "words", sum(x.startswith("####") for x in r), "verses")
    print("\n".join(r[3:28] + r[-10:]))
