#!/usr/bin/env python3
"""Lift the book into JSON the reader can open. Counts must match the book."""

import json
from pathlib import Path

SRC = Path("/tmp/ct/book.txt")
OUT = Path("/workspace/public/book")

LINES = SRC.read_text(encoding="utf-8").splitlines()


def part_span(name: str) -> tuple[int, int]:
    start = None
    for i, line in enumerate(LINES):
        if line.startswith(f"=== PART {name} "):
            start = i
        elif start is not None and line.startswith("=== PART ") and i > start:
            return start, i
    if start is None:
        raise SystemExit(f"part {name} missing")
    return start, len(LINES)


def field_lines(body: list[str]) -> list[dict]:
    rows = []
    for line in body:
        if not line.strip():
            continue
        if line.startswith("|"):
            rows.append({"key": "ROW", "value": line})
            continue
        if line.startswith("BY WAY OF "):
            rows.append({"key": "BY WAY OF", "value": line[len("BY WAY OF ") :]})
            continue
        if ": " in line:
            key, value = line.split(": ", 1)
            caps = key.replace(" ", "").isalpha() and key.upper() == key and len(key) < 40
            if caps:
                rows.append({"key": key, "value": value})
                continue
        rows.append({"key": "LINE", "value": line})
    return rows


def take(rows: list[dict], key: str) -> str:
    for row in rows:
        if row["key"] == key:
            return row["value"]
    return ""


def blocks(span: tuple[int, int]):
    start, end = span
    section = ""
    subsection = ""
    current = None
    loose = []

    def flush():
        nonlocal current
        if current:
            current["fields"] = field_lines(current.pop("body"))
            yield_box.append(current)
            current = None

    yield_box: list = []
    for line in LINES[start:end]:
        if line.startswith("## "):
            flush()
            section = line[3:].strip()
            subsection = ""
        elif line.startswith("### "):
            flush()
            subsection = line[4:].strip()
        elif line.startswith("#### "):
            flush()
            head = line[5:].strip()
            ident, _, title = head.partition(" ")
            current = {
                "id": ident,
                "title": title,
                "section": section,
                "group": subsection,
                "body": [],
            }
        elif line.startswith("CON-"):
            flush()
            loose.append(line)
        else:
            if current is not None:
                current["body"].append(line)
            elif line.strip() and not line.startswith("===") and not line.startswith("# "):
                loose.append(line)
    flush()
    return yield_box, loose


def expect(label: str, got: int, want: int):
    print(f"{label}: {got} (book says {want})")
    if got != want:
        raise SystemExit(f"STOP {label} {got} != {want}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    laws_raw, _ = blocks(part_span("B"))
    laws = []
    for item in laws_raw:
        if not item["id"].startswith("LAW-"):
            continue
        laws.append(
            {
                "id": item["id"],
                "title": item["title"],
                "says": take(item["fields"], "SAYS"),
                "text": take(item["fields"], "TEXT"),
                "app": take(item["fields"], "APP"),
                "test": take(item["fields"], "TEST"),
            }
        )

    lessons_raw, loose_d = blocks(part_span("D"))
    lessons = []
    graded = []
    for item in lessons_raw:
        if item["id"].startswith("LES-"):
            lessons.append(
                {
                    "id": item["id"],
                    "title": item["title"],
                    "section": item["section"],
                    "needs": take(item["fields"], "NEEDS"),
                    "contrast": take(item["fields"], "CONTRAST"),
                    "done": take(item["fields"], "DONE WHEN"),
                    "fields": [f for f in item["fields"] if f["key"] not in {"NEEDS"}],
                }
            )
        elif item["id"].startswith("GR-"):
            graded.append(
                {
                    "id": item["id"],
                    "title": item["title"],
                    "read": take(item["fields"], "READ"),
                    "sound": take(item["fields"], "SOUND"),
                    "new": take(item["fields"], "NEW"),
                    "kjv": take(item["fields"], "KJV"),
                }
            )
    contrasts = []
    for line in loose_d:
        if not line.startswith("CON-"):
            continue
        ident, _, rest = line.partition(": ")
        mark = ""
        shows = ""
        pair = rest
        if ". MARK: " in rest:
            pair, _, after = rest.partition(". MARK: ")
            mark, _, shows = after.partition(". SHOWS: ")
        contrasts.append({"id": ident, "pair": pair, "mark": mark, "shows": shows})

    claims_raw, _ = blocks(part_span("E"))
    claims = []
    for item in claims_raw:
        if not item["id"].startswith("ASK-"):
            continue
        claims.append(
            {
                "id": item["id"],
                "title": item["title"],
                "group": item["group"],
                "passage": take(item["fields"], "PASSAGE"),
                "kjv": take(item["fields"], "KING JAMES"),
                "also": [f["value"] for f in item["fields"] if f["key"] == "ALSO"],
                "words": [f["value"] for f in item["fields"] if f["key"] == "WORD"],
                "says": take(item["fields"], "SAYS"),
                "doesNot": take(item["fields"], "DOES NOT SAY"),
                "argued": take(item["fields"], "STILL ARGUED"),
                "say": take(item["fields"], "SAY IT"),
            }
        )

    words_raw, _ = blocks(part_span("I"))
    words = []
    for item in words_raw:
        if not item["id"].startswith("W-"):
            continue
        words.append(
            {
                "id": item["id"],
                "title": item["title"],
                "group": item["group"],
                "entry": take(item["fields"], "ENTRY"),
                "where": take(item["fields"], "WHERE"),
                "written": take(item["fields"], "WRITTEN"),
                "english": take(item["fields"], "ENGLISH"),
                "kjv": take(item["fields"], "KING JAMES"),
                "greek": take(item["fields"], "GREEK"),
                "same": take(item["fields"], "SAME LETTERS"),
                "like": take(item["fields"], "LOOKS LIKE"),
                "company": take(item["fields"], "KEEPS COMPANY WITH"),
                "read": take(item["fields"], "READ"),
                "sound": take(item["fields"], "SOUND"),
                "verse": take(item["fields"], "KJV"),
                "needs": take(item["fields"], "NEEDS"),
            }
        )

    ch_start, ch_end = part_span("J")
    chapters = []
    book = ""
    easiest = ""
    books = []
    current = None

    def flush_ch():
        nonlocal current
        if current:
            current["fields"] = field_lines(current.pop("body"))
            chapters.append(current)
            current = None

    for line in LINES[ch_start:ch_end]:
        if line.startswith("### "):
            flush_ch()
            book = line[4:].strip()
            easiest = ""
            books.append({"name": book, "easiest": ""})
        elif line.startswith("EASIEST FIRST:"):
            easiest = line.split(": ", 1)[1]
            if books:
                books[-1]["easiest"] = easiest
        elif line.startswith("#### "):
            flush_ch()
            head = line[5:].strip()
            current = {"id": head, "book": book, "body": []}
        elif current is not None:
            current["body"].append(line)
    flush_ch()
    chapter_out = []
    for item in chapters:
        chapter_out.append(
            {
                "id": item["id"],
                "book": item["book"],
                "size": take(item["fields"], "SIZE"),
                "order": take(item["fields"], "READING ORDER"),
                "verbs": take(item["fields"], "VERBS"),
                "own": take(item["fields"], "ITS OWN WORDS"),
                "only": take(item["fields"], "FOUND NOWHERE ELSE"),
                "learn": take(item["fields"], "LEARN FIRST"),
                "reaches": take(item["fields"], "REACHES"),
                "start": take(item["fields"], "START WITH"),
            }
        )

    atoms_raw, _ = blocks(part_span("H"))
    atoms = []
    for item in atoms_raw:
        path = take(item["fields"], "PATH")
        needs = take(item["fields"], "NEEDS")
        atoms.append(
            {
                "id": item["id"],
                "name": item["title"],
                "track": item["section"],
                "path": path,
                "needs": needs,
                "why": take(item["fields"], "WHY"),
                "build": take(item["fields"], "BUILD"),
                "watch": take(item["fields"], "WATCH FOR"),
                "done": take(item["fields"], "DONE WHEN"),
            }
        )

    links = []
    bridges = []
    k_start, k_end = part_span("K")
    plane = ""
    current = None

    def flush_br():
        nonlocal current
        if current:
            current["fields"] = field_lines(current.pop("body"))
            bridges.append(current)
            current = None

    for line in LINES[k_start:k_end]:
        if line.startswith("### "):
            flush_br()
            plane = line[4:].strip()
        elif line.startswith("- L-") or line.startswith("- N-"):
            flush_br()
            body = line[2:]
            ident, _, rest = body.partition(" ")
            links.append({"id": ident, "plane": plane, "text": rest})
        elif line.startswith("#### BR-"):
            flush_br()
            head = line[5:].strip()
            ident, _, title = head.partition(" ")
            current = {"id": ident, "title": title, "body": []}
        elif current is not None:
            current["body"].append(line)
    flush_br()
    bridge_out = []
    for item in bridges:
        bridge_out.append(
            {
                "id": item["id"],
                "title": item["title"],
                "why": take(item["fields"], "WHY ASK"),
                "from": take(item["fields"], "FROM"),
                "to": take(item["fields"], "TO"),
                "direct": take(item["fields"], "DIRECT"),
                "via": take(item["fields"], "BY WAY OF") or next((f["value"] for f in item["fields"] if f["key"].startswith("BY WAY")), ""),
                "middle": take(item["fields"], "THE MIDDLE VERSE"),
                "else": take(item["fields"], "ELSE"),
            }
        )

    ledger_lines = []
    m_start, m_end = part_span("M")
    section = ""
    buckets: list[dict] = []
    buf: list[str] = []

    def flush_led():
        nonlocal buf
        if section and buf:
            buckets.append({"title": section, "lines": buf})
        buf = []

    for line in LINES[m_start:m_end]:
        if line.startswith("## "):
            flush_led()
            section = line[3:].strip()
        elif line.startswith("#### "):
            buf.append(line[5:].strip())
        elif line.strip() and not line.startswith("===") and not line.startswith("# "):
            buf.append(line)
    flush_led()

    expect("laws", len(laws), 26)
    expect("lessons", len(lessons), 55)
    expect("contrasts", len(contrasts), 104)
    expect("graded", len(graded), 100)
    expect("claims", len(claims), 355)
    expect("words", len(words), 800)
    expect("chapters", len(chapter_out), 929)
    expect("atoms", len(atoms), 314)
    expect("links-L", sum(1 for x in links if x["id"].startswith("L-")), 1100)
    expect("links-N", sum(1 for x in links if x["id"].startswith("N-")), 500)
    expect("bridges", len(bridge_out), 30)

    def dump(name: str, data):
        path = OUT / name
        path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"wrote {name} {path.stat().st_size}")

    dump("laws.json", laws)
    dump("lessons.json", lessons)
    dump("contrasts.json", contrasts)
    dump("graded.json", graded)
    dump("claims.json", claims)
    dump("words.json", words)
    dump("books.json", books)
    dump("chapters.json", chapter_out)
    dump("atoms.json", atoms)
    dump("links.json", links)
    dump("bridges.json", bridge_out)
    dump("ledger.json", buckets)
    index = {
        "laws": len(laws),
        "lessons": len(lessons),
        "contrasts": len(contrasts),
        "graded": len(graded),
        "claims": len(claims),
        "words": len(words),
        "chapters": len(chapter_out),
        "atoms": len(atoms),
        "links": len(links),
        "bridges": len(bridge_out),
        "books": len(books),
    }
    dump("index.json", index)
    print("OK", index)


if __name__ == "__main__":
    main()
