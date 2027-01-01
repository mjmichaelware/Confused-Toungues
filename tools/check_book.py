"""Prove the finished text: size, spacing, unique names, no copied lines, no private words, no file over 500 lines."""
import collections, os, re, sys
from pathlib import Path
import atoms
from build_book import NAME, OUT, ROOT, words

LOW, HIGH, LIMIT = 300_000, 500_000, 500
# Plain Bible words such as dumb and fool are glosses here, so they are not on the list.
SNEERS = r"\b(idiot|moron|amazing|incredible|mind-blowing|revolutionary|game-chang\w+|cutting-edge|seamless\w*|leverag\w+)\b"

CHURCH = r"\b(justification|sanctification|propitiation|atonement|soteriolog\w+|eschatolog\w+|hermeneutic\w*|exege\w+|ontolog\w+|incarnat\w+|hypostas\w+|typolog\w+|pericope|salvific|paradigm)\b"
SAME = r"\b(means? the same|copied from|borrowed from)\b"


def check():
    t = (OUT / f"{NAME}.txt").read_text()
    ls, bad = t.splitlines(), []
    n = words(ls)
    if not LOW <= n <= HIGH:
        bad.append(f"{n:,} words, outside {LOW:,} to {HIGH:,}")
    bad += [f"line {i}: two spaces together" for i, x in enumerate(ls, 1) if "  " in x or x != x.strip()][:5]
    bad += [f"line {i}: two full stops: {x[:60]}" for i, x in enumerate(ls, 1) if re.search(r"[^.]\.\.( |$)", x)][:5]
    bad += ["two blank lines together"] if "\n\n\n" in t else []
    bad += [f"line {i}: unfilled mark {m.group()}" for i, x in enumerate(ls, 1) for m in [re.search(r"\{[\w:.]+\}", x)] if m][:5]
    ids = collections.Counter(m.group(1) for x in ls for m in [re.match(r"(?:#### |- )?([A-Z]{1,4}-\d{2,4})\b(?=[ :])", x)] if m)
    bad += [f"{k} names {v} things" for k, v in ids.items() if v > 1][:10]
    used = set(re.findall(r"\bW-\d{4}\b", t)) - set(ids)
    bad += [f"{len(used)} word pages are named but do not exist: {sorted(used)[:5]}"] if used else []
    long = collections.Counter(x for x in ls if len(x.split()) >= 12 and not re.match(r"(KJV|KING JAMES|PASSAGE|ALSO|READ|SOUND|WORD|SAME LETTERS|FROM|TO|THE MIDDLE VERSE|START WITH|LOOKS LIKE|SIZE|COMPARE|- \d+\. )", x))
    bad += [f"said {v} times: {k[:90]}" for k, v in long.items() if v > 1][:10]
    bad += [f"tone: {m.group()} in: {x[:80]}" for x in ls for m in [re.search(SNEERS, x, re.I)] if m and not x.startswith(("KJV", "ENGLISH", "KING JAMES"))][:10]
    bad += [f"church word in SAY IT: {m.group()} in: {x[:80]}" for x in ls for m in [re.search(CHURCH, x, re.I)] if m and x.startswith("SAY IT:")]
    bad += [f"a link claims sameness: {x[:80]}" for x in ls if re.match(r"(- )?(L|X|BR|N)-\d+ ", x) and re.search(SAME, x, re.I)]
    private = [w for w in os.environ.get("CT_PRIVATE", "").split(",") if w]
    for f in [p for d in ("book", "tools", "docs") for p in (ROOT / d).rglob("*") if p.suffix in (".txt", ".py", ".json", ".cjs", ".css", ".md")]:
        s = f.read_text()
        bad += [f"{f.name} holds a private word" for w in private if re.search(rf"\b{re.escape(w)}\b", s)]
        if f.suffix in (".py", ".cjs", ".css") and s.count("\n") > LIMIT:
            bad.append(f"{f.name} is over {LIMIT} lines")
    size = re.search(r"\*\*([\d,]+) words:\*\*", (ROOT / "README.md").read_text())
    body = words([x for x in ls[1:]]) - sum(words(ls[i:i + 2]) for i, x in enumerate(ls) if x.startswith("=== PART "))
    bad += [] if size and size.group(1) == f"{body:,}" else [f"README gives {size and size.group(1)} words, the book has {body:,}"]
    bad += atoms.problems()
    return n, len(ids), bad


if __name__ == "__main__":
    n, k, bad = check()
    print(f"{n:,} words, {k:,} named entries,", "all checks pass" if not bad else "problems:")
    print("\n".join(bad))
    sys.exit(bool(bad))
