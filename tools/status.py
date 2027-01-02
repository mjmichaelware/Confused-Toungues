"""Which atoms are done. Done means the file is there and a test names the atom. Usage: python3 tools/status.py [--write]"""
import collections, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
GATES = [("1", "The text stands", "S"), ("2", "One word, done right", "X"), ("3", "Answers", "C"), ("4", "Lessons", "T"),
         ("5", "Links", "KG"), ("-", "The reading page", "B"), ("6", "The agent", "PA"), ("7", "The land", "V"), ("8", "The door opens", "EQR")]
# What no test here can prove. A gate with a line here stays open until a person has done it, and then the line goes.
PERSON = {"5": "waits for someone who reads Hebrew to check the 60 verses marked by hand", "4": "waits for someone who knows no Hebrew to do lessons 1 to 10", "7": "waits for a three-year-old phone", "8": "waits for a stranger to try it"}


def atoms():
    """[(track, number, name, path)]"""
    for f in sorted((ROOT / "book" / "atoms").glob("*.txt")):
        folder = ""
        for line in f.read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in line.lstrip("@ ").split("|")]
            if line.startswith("@"):
                folder = cells[2]
            elif re.match(r"[A-Z]-\d+$", cells[0]):
                yield f.stem, cells[0], cells[1], os.path.normpath(os.path.join(folder, cells[2]))


def people():
    """The rows of tests/people.md, one list for each of its three tables"""
    tables = re.split(r"(?m)^\| --- .*\n", (ROOT / "tests" / "people.md").read_text(encoding="utf-8"))[1:]
    return [[[c.strip() for c in line.strip("| \n").split("|")] for line in re.match(r"(?:\|.*\n?)*", t)[0].splitlines()] for t in tables]


def done():
    """Atom numbers named by a test, with their file present."""
    named = set()
    for t in (ROOT / "tests").rglob("*"):
        if t.suffix in (".py", ".js", ".cjs", ".mjs"):
            text = t.read_text(encoding="utf-8")
            named |= {f"{a}-{n}" for line in re.findall(r"(?:def test|test\().*", text) for a, n in re.findall(r"(?<![A-Za-z0-9])([A-Z])-?(\d{2,3})(?!\d)", line.replace("_", " "))}
            named |= {f"{a}-{n}" for a, n in re.findall(r"\bAtom ([A-Z])-(\d{2,3})", text)}
    return {number for _, number, _, path in atoms() if number in named and (ROOT / path).exists()}


def table():
    ok, by = done(), collections.defaultdict(list)
    for track, number, *_ in atoms():
        by[track].append(number)
    rows = ["| Gate | Atoms built and tested | |", "| --- | --- | --- |"]
    for gate, name, tracks in GATES:
        every = [n for t in tracks for n in by[t]]
        have = sum(n in ok for n in every)
        label = f"{gate}. {name}" if gate.isdigit() else name  # the book gives the reading page no gate
        rows.append(f"| {label} | {have} of {len(every)} | {PERSON.get(gate, 'proved') if have == len(every) else 'started' if have else 'not started'} |")
    total = sum(map(len, by.values()))
    return rows + [f"| **All** | **{sum(n in ok for ns in by.values() for n in ns)} of {total}** | |"]


if __name__ == "__main__":
    if "--write" in sys.argv:
        p = ROOT / "README.md"
        t = p.read_text(encoding="utf-8")
        p.write_text(re.sub(r"(<!-- status: written by tools/status.py -->\n).*?(\n<!-- end status -->)", lambda m: m[1] + "\n".join(table()) + m[2], t, flags=re.S), encoding="utf-8")
    print("\n".join(table()))
    if "--missing" in sys.argv:
        print(*[f"{n} {name} {path}" for _, n, name, path in atoms() if n not in done()], sep="\n")
