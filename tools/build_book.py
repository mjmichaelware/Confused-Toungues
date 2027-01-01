"""Put the whole book together: one text file for an AI to read, one list of parts for the PDF."""
import collections, concurrent.futures, importlib, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs"
NAME = "Hebrew_Book_of_Knowledge"
# letter, title, one line, hand-written files or modules that render themselves, how it was made
PARTS = [
    ("A", "Before you start", "What this is, how to use it, and how sure each line is", ["00_front.txt"], "written"),
    ("B", "The ontology as rules", "Distinction first. Each law has a place in the app and a test", ["10_laws.txt"], "written"),
    ("C", "Research", "What is lost, what a link is, and how to see 483 million of anything", ["20_research.txt", "25_rivals.txt"], "written"),
    ("D", "Hebrew from nothing", "Fifty-five lessons, the contrast pairs, and a hundred verses from easy to hard", ["30_lessons.txt", "contrasts", "graded"], "written, verses filled in by code"),
    ("E", "The answer desk", "What people say, and what the page says", ["claims"], "written, verses and counts filled in by code"),
    ("F", "Data and math", "Sources, tables, formulas, chance and the map", ["50_spec.txt"], "written"),
    ("G", "The system", "The agent, the trainer, the public site, and how it all looks", ["60_system.txt"], "written"),
    ("H", "The build atoms", "One file, one job, one test. In an order with no loops", ["atoms"], "written, callers and order worked out by code"),
    ("I", "Word pages", "The eight hundred commonest words that are not names", ["wordpages"], "computed"),
    ("J", "Chapter pages", "What to know before you read each of 929 chapters", ["chapterpages"], "computed"),
    ("K", "Links and bridges", "Which verses share words that chance would not give them", ["linkpages", "bridge"], "computed"),
    ("L", "Tables", "Readings word by word, real verb forms, and where words merge", ["tables"], "computed"),
    ("M", "The ledger", "What was not checked, and where everything came from", ["90_reference.txt"], "written"),
]


def piece(name):
    """Finished lines of one source. Runs in its own process."""
    if name.endswith(".txt"):
        from parts import render
        lines, bad = render(name)
    else:
        m = importlib.import_module(name)
        bad = m.problems() if hasattr(m, "problems") else []
        lines = m.render()
        if isinstance(lines, tuple):
            lines, more = lines
            bad = bad + more
    return name, [" ".join(x.split()) for x in lines if x.strip()], bad


def words(lines):
    """Tokens that hold a letter or a digit. Signs, bullets and bars are not words."""
    return sum(any(c.isalnum() for c in t) for x in lines for t in x.split())


def gather():
    names = [n for p in PARTS for n in p[3]]
    with concurrent.futures.ProcessPoolExecutor(4) as pool:
        got = {n: (ls, bad) for n, ls, bad in pool.map(piece, names)}
    bad = [b for n in names for b in got[n][1]]
    return [(*p, [x for n in p[3] for x in got[n][0]]) for p in PARTS], bad


def as_text(parts):
    out = []
    for k, title, line, _, how, lines in parts:
        out += ["", f"=== PART {k} | {title} ===", line + ". " + how[0].upper() + how[1:]]
        for x in lines:
            if re.match(r"##? ", x) or x.startswith("### "):
                out.append("")
            out.append(x)
    return "\n".join(["HEBREW BOOK OF KNOWLEDGE", *out]).replace("\n\n\n", "\n\n") + "\n"


def hand_words():
    """Words typed by hand, before code fills anything in."""
    b = ROOT / "book"
    files = [*b.glob("parts/*.txt"), *b.glob("claims/*.txt"), *b.glob("atoms/*.txt"), b / "contrasts.txt", b / "glosses.txt"]
    return sum(words(f.read_text().splitlines()) for f in files)


def tally(parts):
    al = [x for p in parts for x in p[5]]
    n = lambda pat: sum(bool(re.match(pat, x)) for x in al)
    return dict(words=words(al), by_part={p[0]: words(p[5]) for p in parts}, hand=hand_words(), laws=n(r"#### LAW-"),
                lessons=n(r"#### LES-"), pairs=n(r"CON-\d"), graded=n(r"#### GR-"), claims=n(r"#### ASK-"), atoms=n(r"#### [A-VX-Z]-\d+ "),
                word_pages=n(r"#### W-"), chapters=n(r"READING ORDER: "), links=n(r"- [LN]-\d{4}"), bridges=n(r"#### BR-"))


START, END = "<!-- numbers: written by tools/build_book.py -->", "<!-- end of numbers -->"


def front_page(parts, text):
    """Put this build's size, and the line where each part starts, into the README."""
    c = tally(parts)
    at = {m.group(1): i for i, x in enumerate(text.splitlines(), 1) if (m := re.match(r"=== PART (\w) ", x))}
    ends = [*[v - 2 for v in list(at.values())[1:]], text.count("\n")]
    rows = [f"| {p[0]} | {p[1]} | {c['by_part'][p[0]]:,} | {a:,} to {e:,} |" for p, a, e in zip(parts, at.values(), ends)]
    block = "\n".join([START, f"**{c['words']:,} words:** {c['lessons']} lessons, {c['claims']} answers, {c['laws']} laws, {c['atoms']} build atoms, {c['word_pages']} word pages, {c['chapters']} chapter pages and {c['links']:,} verse links.", "",
                       "| Part | What it is | Words | Lines in the text file |", "|---|---|---|---|", *rows, END])
    f = ROOT / "README.md"
    a, _, b = f.read_text().partition(START)
    f.write_text(a + block + b.partition(END)[2])


if __name__ == "__main__":
    parts, bad = gather()
    print("\n".join(bad) or "no problems in any part")
    OUT.mkdir(exist_ok=True)
    t = as_text(parts)
    (OUT / f"{NAME}.txt").write_text(t)
    front_page(parts, t)
    print({k: v for k, v in tally(parts).items()}, f"{len(t) / 1e6:.1f} MB")
