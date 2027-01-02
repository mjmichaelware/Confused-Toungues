"""The contrast pairs: each form must stand in the verse named for it."""
import functools
from pathlib import Path
from corpus import strip_accents
from parts import attested, key
from say import say
from texts import title
from wordpages import verse_info

SRC = Path(__file__).resolve().parent.parent / "book" / "contrasts.txt"


@functools.cache
def load():
    out, head = [], ""
    for i, line in enumerate(SRC.read_text().splitlines(), 1):
        if line.startswith("# "):
            head = line[2:]
        elif line.strip():
            f = [x.strip() for x in line.split(" | ")]
            if len(f) != 7:
                raise ValueError(f"contrasts.txt:{i} has {len(f)} fields")
            out.append((i, head, *f))
    return out


def pieces(ref):
    out = set()
    for w in verse_info()[ref][1]:
        b = w.text.split("/")
        out |= {key("".join(b[i:j])) for i in range(len(b)) for j in range(i + 1, len(b) + 1)}
    return out


def problems():
    bad = []
    for i, _, a, b, mark, _, ra, rb, _ in load():
        for f, r in ((a, ra), (b, rb)):
            if key(f) not in pieces(r):
                near = [strip_accents(w.text) for w in verse_info()[r][1] if set(key(f)) & set("אבגדהוזחטיכלמנסעפצקרשת") <= set(key(w.text))]
                bad.append(f"contrasts.txt:{i} {f} is not in {r}; near: {' '.join(near)}")
    return bad


def render():
    out, now = [f"## {len(load())} contrast pairs", "HOW TO USE: cover the right side. Say what differs. Then look. Each line gives one pole, the other pole, the mark that parts them, and what you can now see",
                "CHECKED BY CODE: each form stands in the verse beside it"], None
    for k, (_, head, a, b, mark, shows, ra, rb, lesson) in enumerate(load(), 1):
        if head != now:
            now = head
            out.append("### " + head)
        s = lambda f: attested().get(key(f)) or say(f)
        out.append(f"CON-{k:03d}: {a} {s(a)}, {title(ra)}; {b} {s(b)}, {title(rb)}. MARK: {mark}. SHOWS: {shows.replace(" / ", "; ")}. LESSON: {lesson}")
    return out


if __name__ == "__main__":
    print("\n".join(problems()) or "all forms found")
    print(len(load()), "pairs", len(" ".join(render()).split()), "words")
