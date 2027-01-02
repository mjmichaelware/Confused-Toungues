"""The public site as plain files, for any free host: python3 -m src.serve.export FOLDER. Nothing of the person's own part is in it, and no file is over 200 KB but the fonts."""

import concurrent.futures
import html
import json
import os
import re
import shutil
import sys
from pathlib import Path

from src.data.fetch import home
from src.data.store import connect
from src.serve import how, routes, seek, shell

LIMIT = 200_000
PACKS = {"verse": 20, "card": 100, "word": 5, "river": 100, "uses": 4}  # how many numbers share one file
LISTED = 200  # uses of a word that are shown with their lines; the page of the word names every place
LINK = re.compile(r'\?(bridge|river|visions)=([\w.+-]+)')


def packed(name):
    """The file a record lies in, and its name there. web/js/data.js says the same."""
    kind, _, key = name.partition("/")
    number = re.search(r"\d+$", key) if kind in PACKS else None
    return (f"{kind}/{key[:number.start()]}{int(number[0]) // PACKS[kind]}", key) if number else (name, None)


def names(db):
    """Every record a page of the public site can ask for."""
    codes = [f"{r['language']}{r['number']}" for r in db.execute("SELECT language, number FROM lemma WHERE count > 0 ORDER BY language, number")]
    verses = [r[0] for r in db.execute("SELECT id FROM verse ORDER BY place")]
    chapters = list(dict.fromkeys(v.rsplit(".", 1)[0] for v in verses))
    yield from ("maps", "chapters", "books", "claims", "lessons", "exhibits")
    yield from (f"{kind}/{c}" for kind in ("word", "card", "river") for c in codes)
    yield from (f"uses/book.{at}.{r['language']}{r['number']}" for r in db.execute("SELECT language, number, count FROM lemma WHERE count > 0") for at in range(0, min(r["count"], LISTED), 100))
    yield from (f"verse/{v}" for v in verses)
    yield from (f"{kind}/{c}" for kind in ("chapter", "about", "pairs") for c in chapters)
    yield from (f"claim/{r[0]}" for r in db.execute("SELECT number FROM claim"))
    yield from (f"lesson/{r[0]}" for r in db.execute("SELECT number FROM lesson"))
    yield from (f"exhibit/{name}" for name, *_ in routes.record(db, "exhibits"))
    yield from (f"letters/{pair}" for pair in routes.letters.PAIRS)
    yield from (f"map/{name}/{k}/{x}.{y}" for name, held in routes.record(db, "maps")["maps"].items() for k, x, y in held["sheets"])
    yield from (f"visions/{a}-{b}" for a, b, *_ in routes.record(db, "chapters"))
    linked = {f"{kind}/{key}" for at in routes.WEB.rglob("*") if at.suffix in (".html", ".json") for kind, key in LINK.findall(at.read_text(encoding="utf-8"))}
    yield from sorted(name for name in linked if name.startswith("bridge/") and "-" in name or "+" in name)


def _write(out, name, body):
    at = out / "data" / (name if isinstance(body, bytes) else f"{name}.json")
    given = body if isinstance(body, bytes) else routes.as_json(body)
    if len(given) > LIMIT:
        raise ValueError(f"{name} is {len(given):,} bytes, over the limit of {LIMIT:,}.")
    at.parent.mkdir(parents=True, exist_ok=True)
    at.write_bytes(given)
    return len(given)


def write(out, files):
    """Write some files: {file: [records]}. Gives (files, bytes, records that do not exist). Runs in a process of its own."""
    db, count, size, missing = connect(readonly=True), 0, 0, []
    for name, records in files.items():
        held = {}
        for record in records:
            try:
                body = routes.record(db, record)
            except routes.NotHere:  # the Greek chapters have no page of facts, and a word nobody translated has no river
                missing.append(record)
                continue
            if record.startswith("uses/"):
                body |= {"orders": ["book"], "held": min(body["count"], LISTED)}
            held[packed(record)[1]] = body
        if held:
            size += _write(out, name, held.get(None, held))
            count += 1
    db.close()
    return count, size, missing


def pages(out):
    """The pages themselves, marked so that the scripts know there is no server behind them."""
    shutil.copytree(routes.WEB, out, dirs_exist_ok=True)
    mark = f'<html lang="en" data-packs="{html.escape(json.dumps(PACKS), quote=True)}"'
    for name, text in (("index.html", (routes.WEB / "index.html").read_text(encoding="utf-8")), ("how.html", how.page().decode()), ("help.html", (routes.WEB / "help.html").read_text(encoding="utf-8"))):
        (out / name).write_text(shell.dress(text).replace('<html lang="en"', mark, 1), encoding="utf-8")
    (out / "sw.js").write_bytes(shell.worker())


def plan(db):
    """file -> the records in it"""
    files = {}
    for name in names(db):
        files.setdefault(packed(name)[0], []).append(name)
    return files


def start(out, db):
    """Everything but the records: the pages, and what the search needs."""
    pages(out)
    return [(1, _write(out, name, body), []) for name, body in seek.files(db)]


def build(out, jobs=os.cpu_count() or 1):
    """The whole site. (files, bytes, records that do not exist)"""
    out, db = Path(out), connect(readonly=True)
    files, done = plan(db), start(out, db)
    shares = [dict(list(files.items())[i::jobs * 4]) for i in range(jobs * 4)]
    try:
        with concurrent.futures.ProcessPoolExecutor(jobs) as pool:
            done += pool.map(write, [out] * len(shares), shares)
    except (ImportError, OSError, NotImplementedError):  # some phones cannot run workers side by side
        done += [write(out, share) for share in shares]
    return sum(d[0] for d in done), sum(d[1] for d in done), [name for d in done for name in d[2]]


def main(given):
    if len(given) != 1:
        return "Name an empty folder: python3 -m src.serve.export FOLDER"
    out = Path(given[0])
    if out.exists() and any(out.iterdir()):
        return f"{out} is not empty. Name a new folder, so that nothing of yours is written over."
    count, size, missing = build(out)
    print(f"{count:,} files of data, {size / 1e6:,.0f} MB, from {home() / 'book.db'}. {len(missing):,} records do not exist and were left out. Open {out / 'index.html'} through any web server.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
