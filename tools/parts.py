"""Turn the hand-written parts into finished text. Every form, verse, count and measurement in them is looked up, never trusted."""
import collections, functools, json, re
import unicodedata
from pathlib import Path
from corpus import consonants, strip_accents, strongs, verses
from evidence import count
from say import say
from texts import NT, english_ref, title, verse_text
from wordpages import gloss, ranked, say_word, spoken, tag, uses, verse_info

ROOT = Path(__file__).resolve().parent.parent
PARTS = ROOT / "book" / "parts"
NAMES22 = ("alef bet gimel dalet he vav zayin chet tet yod kaf lamed mem nun samekh ayin pe tsadi qof resh shin tav").split()
FINAL = dict(zip("כמנפצ", "ךםןףץ"))
SOUND22 = ["silent", "b or v", "g", "d", "h", "v", "z", "ch as in loch", "t", "y", "k or kh", "l", "m", "n", "s", "silent", "p or f", "ts", "k, written q", "r", "sh or s", "t"]
ONCE_WAS = ["a catch in the throat", "", "", "", "", "w", "", "a rasp deep in the throat", "a heavy t", "", "", "", "", "", "", "a squeeze deep in the throat", "", "a heavy s", "a k far back", "", "two sounds, told apart by the dot", "t and soft th"]


def key(f):
    return unicodedata.normalize("NFD", strip_accents(f)).translate({0x200D: None, 0x5BE: None})


@functools.cache
def attested():
    """Every written word and every joined piece of a word, without chant marks -> the sound of its commonest pointing."""
    out = {}
    for _, ws in verses():
        for w in ws:
            out.setdefault(key(w.text), say_word(w))
            bits = w.text.split("/")
            for i in range(len(bits)):
                for j in range(i + 1, len(bits) + 1):
                    out.setdefault(key("".join(bits[i:j])), say("".join(bits[i:j]), w.morph[2:4] in ("qp", "pp", "hp", "Np")))
    return out


@functools.cache
def numbers():
    return {"m": json.loads((ROOT / "book" / "measured.json").read_text()), "l": json.loads((ROOT / "book" / "measured_links.json").read_text())}


def dig(kind, path):
    d = numbers()[kind]
    for k in path.split("."):
        d = d[int(k)] if isinstance(d, list) else d[k]
    return d


def shown(x):
    return f"{x:,}" if isinstance(x, (int, float)) else str(x)


def verse(ref):
    o, e = verse_text(ref)
    er = ref if ref.split(".")[0] in NT else english_ref(ref)
    s = "" if ref.split(".")[0] in NT else " / " + " ".join(say_word(w) for w in verse_info()[ref][1])
    return f"{title(ref)} {o}{s} / {e}" + (f" ({title(er)} in English Bibles)" if er != ref else "")


def letters():
    c = collections.Counter(x for _, ws in verses() for w in ws for x in consonants(w.text))
    out = []
    for i, x in enumerate("אבגדהוזחטיכלמנסעפצקרשת"):
        n = c[x] + c[FINAL.get(x, "")]
        out.append(f"| {x}{' ' + FINAL[x] if x in FINAL else ''} | {NAMES22[i]} | {SOUND22[i]} | {ONCE_WAS[i] or 'the same'} | {[1, 10, 100][i // 9] * (i % 9 + 1)} | {n:,} |")
    return "\n".join(["| Letter | Name | Sound now | Long ago | Counts as | Times written |"] + out)


def stem_table():
    s = dig("m", "stems")
    return ", ".join(f"{a} {b:,}" for a, b in s[:7])


def top_verbs():
    vs = [n for n in ranked()[:200] if sum(m[:1] == "V" for _, _, m, _ in uses()[n]) * 2 > len(uses()[n])][:10]
    return "\n".join(["| Verb | Uses | Story form: and he |"] + [f"| {tag(n)} | {len(uses()[n]):,} | " + next((f"{f} {s}" for f, s in story(n)), "") + " |" for n in vs])


def story(n):
    c = collections.Counter((strip_accents(w.text), say_word(w)) for r, ws in verses() for w in ws if f"c/{n}" in w.lemma.split(" ")[0] and "w3ms" in w.morph)
    return [x for x, _ in c.most_common(1)]


TABLES = {"letters": letters, "stems": stem_table, "topverbs": top_verbs}


def fill(line, at, bad):
    """Replace every {...} in a line; note what cannot be proved."""
    def one(m):
        k = m.group(1)
        try:
            if k in TABLES:
                return TABLES[k]()
            if re.fullmatch(r"[HG]\d+", k):
                return shown(count(k))
            a, b = k.split(":", 1)
            if a == "f":
                if key(b) not in attested():
                    bad.append(f"{at}: {b} is not written in the Hebrew Bible")
                    return b
                return f"{b} {attested()[key(b)]}"
            if a == "w":
                return tag(int(b))
            if a == "v":  # a verse with a sentence after it ends in a full stop, whatever the verse ended in
                x = verse(b)
                return x if m.string[m.end():m.end() + 1] != " " or x[-1] in ".?!" else x.rstrip(",;:") + "."
            if a == "n":
                return b
            if a == "stem":
                t = dict(map(tuple, dig("m", "stems")))
                return f"{100 * t[b] / sum(t.values()):.0f}%"
            if a == "top":  # links from one New Testament book to one Hebrew book
                x, y = b.split(":")
                return shown(dict(map(tuple, dig("l", f"sources.{x}.top")))[y])
            if a == "pct":
                return f"{100 * dig('m', b):.0f}%"
            return shown(dig(a, b))
        except Exception as e:
            bad.append(f"{at}: cannot fill {{{k}}}: {type(e).__name__} {e}")
            return k
    return re.sub(r"\{([^{}]+)\}", one, line)


def render(name):
    """(finished lines, problems) for one file in book/parts."""
    bad, out = [], []
    for i, line in enumerate((PARTS / name).read_text().splitlines(), 1):
        if line.strip():
            out += fill(line.rstrip(), f"{name}:{i}", bad).split("\n")
    return out, bad


if __name__ == "__main__":
    import sys
    for f in sys.argv[1:] or sorted(p.name for p in PARTS.glob("*.txt")):
        r, b = render(f)
        print(f, len(" ".join(r).split()), "words", len(b), "problems", *b, sep="\n  ")
