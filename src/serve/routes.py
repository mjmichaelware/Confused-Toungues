"""One address for each question. The names never change, so a link sent today still opens next year.

Pages: /?word=H6763  /?verse=Exod.26.20  /?claim=16  /?claim=all  /?ask=Eve+ate+an+apple  /?find=hesed
Records: /data/word/H6763.json  /data/chapter/Exod.26.json  /data/claim/16.json  /data/claims.json  /data/books.json  /find?q=hesed  /ask?q=Eve+ate+an+apple
"""

import html
import json
import re
from pathlib import Path

from src.claim import find as claim_find
from src.claim import packet, store
from src.lex import chapter, page, refs, search
from src.serve import readable
from src.serve.nothere import NotHere

WEB = Path(__file__).resolve().parents[2] / "web"
KINDS = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
         ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8", ".svg": "image/svg+xml", ".webmanifest": "application/manifest+json"}
WORD, CHAPTER = re.compile(r"^([HG])(\d{1,5})$"), re.compile(r"^(\w{2,7})\.(\d{1,3})$")


def word(db, name):
    found = WORD.match(name)
    body = found and page.get(db, found[1], int(found[2]))
    if not body:
        raise NotHere(f"No word has the number {name}.")
    return body


def one_chapter(db, name):
    found = CHAPTER.match(name)
    body = found and chapter.chapter(db, found[1], int(found[2]))
    if not body:
        raise NotHere(f"No chapter is called {name}.")
    return body


def one_claim(db, name):
    body = packet.for_claim(db, int(name)) if name.isdecimal() and len(name) < 6 else None
    if not body:
        raise NotHere(f"No claim has the number {name}.")
    return body


def ask(db, text):
    """The facts about something nobody has checked."""
    if not text.strip():
        raise NotHere("Type what you heard, such as: Eve ate an apple.")
    return packet.for_text(db, " ".join(text.split())[:300])


def find(db, text):
    """What a person typed, read four ways: a place, something people say, a word, a half-remembered verse."""
    text = text[:300]
    place = refs.parse(text)
    verses = refs.verses(db, place)
    return {"asked": text, "place": {"shown": refs.shown(place), "verses": verses[:200]} if verses else None, "claims": claim_find.find(db, text),
            "words": search.words(db, text) if len(text.split()) < 4 else [], "verses": [] if verses else search.verses(db, text)}


RECORDS = {"word": word, "chapter": one_chapter, "claim": one_claim}


def record(db, path):
    """The record behind a /data/ address. The public site keeps the same records as files under the same names."""
    name = path.removesuffix(".json")
    if name == "books":
        return chapter.books(db)
    if name == "claims":
        return store.listing(db)
    kind, _, rest = name.partition("/")
    if kind not in RECORDS:
        raise NotHere("There is nothing at this address.")
    return RECORDS[kind](db, rest)


def file(path):
    """A file of the site, and nothing outside its folder."""
    at = (WEB / path.lstrip("/")).resolve()
    if not at.is_relative_to(WEB) or not at.is_file() or at.suffix not in KINDS:
        raise NotHere("There is nothing at this address.")
    return KINDS[at.suffix], at.read_bytes()


def shell(db, asked):
    """The one HTML page, with the readable form of the address already inside it."""
    text = (WEB / "index.html").read_text(encoding="utf-8")
    name, body = readable.page(db, asked, RECORDS | {"find": find, "ask": ask, "claims": store.listing})
    if body:
        text = re.sub(r"(?s)<!-- home -->.*<!-- end home -->", lambda _: body, text)
        text = text.replace("<title>", f"<title>{html.escape(name)} · ", 1)
    return text.encode()


def answer(db, path, asked):
    """(status, kind, body) for one request."""
    try:
        if path == "/":
            return 200, KINDS[".html"], shell(db, asked)
        if path == "/find":
            return 200, KINDS[".json"], as_json(find(db, asked.get("q", "")))
        if path == "/ask":
            return 200, KINDS[".json"], as_json(ask(db, asked.get("q", "")))
        if path.startswith("/data/"):
            return 200, KINDS[".json"], as_json(record(db, path[6:]))
        kind, body = file(path)
        return 200, kind, body
    except NotHere as err:
        if path == "/":
            return 404, KINDS[".html"], (WEB / "index.html").read_bytes()
        return 404, KINDS[".json"], as_json({"problem": str(err)})


def as_json(body):
    return json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
