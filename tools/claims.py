"""Read the answer desk source files, prove every reference and word in them, and write the finished entries."""
import functools, re, sys
from pathlib import Path
from corpus import verses
from evidence import both, count, has, uses, greek_words, word_line, verse_sets, greek_verse_sets
from texts import NT, TITLE, title, verse_text, english_ref

SRC = Path(__file__).resolve().parent.parent / "book" / "claims"
FIELDS = {"s": "SAYS", "n": "DOES NOT SAY", "o": "STILL ARGUED", "a": "SAY IT"}


def fill(text, where=""):
    """{H6763} uses; {H6763 Exod} uses in one book; {H157+H3701} verses holding both."""
    def sub(m):
        code, _, book = m.group(1).partition(" ")
        if "+" in code:
            return f"{len(both(code.split('+'), book)):,}"
        if book:
            n = int(code[1:])
            return str(sum(r.startswith(book + ".") for r, *_ in uses()[n]) if code[0] == "H" else greek_words()[n][3][book])
        return f"{count(code):,}"
    return re.sub(r"\{([HG]\d+(?:\+[HG]\d+)*(?: \w+)?)\}", sub, text)


@functools.cache
def load():
    """[(section, claim dict)] in file order."""
    out, sec, now = [], "", None
    for f in sorted(SRC.glob("*.txt")):
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            k, t = line[0], line[2:].strip()
            if k == "#":
                sec = t
            elif k == "=":
                now = dict(claim=t, at=f"{f.name}:{i}", refs=[], words=[], absent=[], free=[])
                out.append((sec, now))
            elif k == "@":
                now["refs"] = t.split()
            elif k == "w":
                now["words"] = t.split()
            elif k == "x":
                place, *codes = t.split()
                now["absent"].append((place, codes))
            elif k == "k":  # words shown for contrast, not expected in the passages
                now["free"] = t.split()
            elif k in FIELDS:
                now[k] = t
            else:
                raise SystemExit(f"{f.name}:{i}: unknown line {line[:40]!r}")
    return out


def problems():
    known = {r for r, _ in verses()} | set(greek_verse_sets())
    bad, seen = [], {}
    for _, c in load():
        for r in c["refs"]:
            if r not in known:
                bad.append(f"{c['at']}: no such verse {r}")
        for w in c["words"]:
            if not any(r in known and has(w, r) for r in c["refs"]):
                hit = [r for r in c["refs"] if r in known]
                bad.append(f"{c['at']}: {w} is in none of {' '.join(hit)}")
        for place, codes in c["absent"]:
            side = greek_verse_sets(True) if place.split(".")[0] in NT else verse_sets()
            for w in codes:
                hit = [r for r, s in side.items() if (r + ".").startswith(place + ".") and int(w[1:]) in s]
                if hit:
                    bad.append(f"{c['at']}: {w} is in {hit[:3]} after all")
        for k in "sna":
            if k not in c:
                bad.append(f"{c['at']}: field {k} is missing")
        if c["claim"] in seen:
            bad.append(f"{c['at']}: repeats {seen[c['claim']]}")
        seen[c["claim"]] = c["at"]
    return bad


def place_name(p):
    b, *cv = p.split(".")
    return f"{TITLE[b]} {':'.join(cv)}".strip()


def entry(i, c):
    """Finished lines for one claim."""
    main, *more = c["refs"]
    orig, eng = verse_text(main)
    o = [f"#### ASK-{i:03d} {c['claim']}", f"PASSAGE: {title(main)} {orig}"]
    er = main if main.split(".")[0] in NT else english_ref(main)
    o.append(f"KING JAMES{'' if er == main else ' (' + title(er) + ')'}: {eng}")
    for r in more:
        er = r if r.split(".")[0] in NT else english_ref(r)
        o.append(f"ALSO: {title(r)}{'' if er == r else ', English ' + er.split('.', 1)[1].replace('.', ':')}. {verse_text(r)[1]}")
    o += [f"WORD: {word_line(w)}." for w in c["words"]]
    o += [f"COMPARE: {word_line(w)}." for w in c["free"]]
    for place, codes in c["absent"]:
        o += [f"ABSENT: {word_line(w).split(';')[0]} is nowhere in {place_name(place)}." for w in codes]
    o += [f"{FIELDS[k]}: {fill(c[k])}" for k in "snoa" if k in c]
    return o


def render():
    out, sec = [], None
    for i, (s, c) in enumerate(load(), 1):
        if s != sec:
            out.append(f"### {s}")
            sec = s
        out += entry(i, c)
    return out


if __name__ == "__main__":
    bad = problems()
    print("\n".join(bad) or "every verse and word checks out")
    print(len(load()), "claims", len(" ".join(render()).split()), "words")
    sys.exit(bool(bad))
