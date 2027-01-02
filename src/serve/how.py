"""The page that says how we know: the sources, the chance tables and the ledger, each taken from the file or the count that holds it."""

import html
import json
import re
from pathlib import Path

from src.link import chance
from src.serve.readable import safe

ROOT = Path(__file__).resolve().parents[2]
MARK = re.compile(r"<!-- (credits|pins|chance|order|ledger|corrections) -->")
LINES = [("verse H", "Two verses of the Hebrew Bible share rare words"), ("verse across", "A verse of the Hebrew Bible and one of the New Testament share rare Greek words"),
         ("word H", "The same rare words in the same order, in Hebrew"), ("word G", "The same rare words in the same order, in Greek"), ("passage H", "Verses of one passage answer verses of another")]


def markdown(name):
    """The rows of the first table of a file, without its head."""
    rows = [[cell.strip() for cell in line.strip().strip("|").split(" | ")] for line in (ROOT / name).read_text(encoding="utf-8").splitlines() if line.startswith("|")]
    return rows[2:]


def _cell(text):
    """Markdown links and `code` as HTML, and nothing else."""
    text = re.sub(r"\[([^\]]+)\]\((https://[^)]+)\)", r'<a href="\2">\1</a>', safe(text))
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", text)


def _table(heads, rows, name):
    return f'<div class="scroll" role="region" tabindex="0" aria-label="{html.escape(name, quote=True)}"><table><caption>{name}</caption><thead><tr>' + "".join(f'<th scope="col">{h}</th>' for h in heads) + "</tr></thead><tbody>" \
        + "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows) + "</tbody></table></div>"


def _count(n):
    return f"{round(n):,}" if n >= 10 or n == round(n) else f"{n:.1f}"


def chances():
    """[what, bits, real, by luck] for every kind of link, at the lowest and the highest line that was counted."""
    held = chance.numbers().get("lines", {})
    for key, says in LINES:
        found = held.get(key, {})
        for bits in list(found)[:: max(1, len(found) - 1)]:
            yield says, "any" if bits == "0" else bits, _count(found[bits]["real"]), _count(found[bits]["shuffled"])


def order():
    """The same words in step and turned around, and whole chapters, each beside its luck."""
    n = chance.numbers()
    if not n:
        return []
    return [("Three words repeated in the same order inside one verse", _count(n["same_order"]["real"]), _count(n["same_order"]["shuffled"])), ("Three words repeated in the opposite order, as a mirror", _count(n["deep_mirrors"]["real"]), _count(n["deep_mirrors"]["shuffled"])),
            ("Whole chapters that fold in the middle", str(len(n["chapters"]["found"])), _count(n["chapters"]["by_luck"])), ("Two random verses with a bridge between them, in 600 pairs", "", str(n["bridge"]["bridged_by_luck"]))]


def page():
    """web/how.html with its tables filled in."""
    pins = {}
    for pin in json.loads((ROOT / "src/data/pins.json").read_text(encoding="utf-8")):
        pins.setdefault((pin["repository"], pin["commit"]), []).append(pin["path"])
    tables = {
        "credits": lambda: _table(["Source", "What it gives here", "How it asks to be named", "Licence"], [map(_cell, row) for row in markdown("CREDITS.md")], "Everything this is built from"),
        "pins": lambda: _table(["Source", "Version", "Files"], [(html.escape(repo), f"<code>{commit[:12]}</code>", len(files)) for (repo, commit), files in pins.items()], "The exact version of each, so that anyone can build the same book"),
        "chance": lambda: _table(["Kind of link", "Bits or more", "In the Bible", "By luck"], list(chances()), "How many links there are, and how many the same words make when they are dealt out at random"),
        "order": lambda: _table(["What was counted", "In the Bible", "By luck"], order(), "Order inside a verse"),
        "ledger": lambda: _table(["What", "Why it is open", "How to check it"], [map(_cell, row) for row in markdown("LEDGER.md")], "What nobody has checked yet"),
        "corrections": lambda: _table(["Date", "What it said", "What it says now", "How it was found"], [map(_cell, row) for row in markdown("CORRECTIONS.md")], "Every mistake that was found and mended"),
    }
    return MARK.sub(lambda m: tables[m[1]](), (ROOT / "web/how.html").read_text(encoding="utf-8")).encode()
