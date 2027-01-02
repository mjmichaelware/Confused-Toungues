"""One address for each question. The names never change, so a link sent today still opens next year.

Pages: /?word=H6763  /?claim=16  /?claim=all  /?ask=Eve+ate+an+apple  /?find=hesed
       /?map=all  /?map=Ps.35.4-Ps.40.15&in=english  /?bridge=Gen.3.16-Gen.4.7  /?visions=Ezek.1-Rev.4  /?river=H2617
       /?exhibit=tsela  /?exhibit=all  /?log=all  /?settings=all  /?learn=today  /?lesson=1  /?train=pairs  /?read=Gen.1.1  /?notes=all   and the reading pages, which are named in src/read/__init__.py
Records: /data/word/H6763.json  /data/claim/16.json  /data/claims.json  /data/books.json  /data/lesson/1.json  /data/lessons.json  /data/letters/דר.json
         /data/maps.json  /data/map/original/0/3.5  /data/pairs/Ps.35.json  /data/bridge/Gen.3.16-Gen.4.7.json  /data/chapters.json  /data/visions/Ezek.1-Rev.4.json  /data/river/H2617.json  /data/exhibits.json  /data/exhibit/tsela.json
Answers: /find?q=hesed  /ask?q=Eve+ate+an+apple  and /mine/..., which is the person's own part and is in person.py
"""

import html
import json
import re
from pathlib import Path

from src.claim import find as claim_find
from src.claim import packet, store
from src.data.fetch import home
from src.data.store import Busy
from src.learn import letters
from src.learn import store as lessons
from src.lex import page, refs, river, search
from src.read import RECORDS as RECORDS_TO_READ
from src.link import pair, tiles, visions
from src.read import chapter, exhibit, margin
from src.serve import desk, how, person, readable, shell
from src.serve.device import share
from src.serve.nothere import NotHere

WEB = Path(__file__).resolve().parents[2] / "web"
KINDS = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
         ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8", ".svg": "image/svg+xml", ".webmanifest": "application/manifest+json"}
WORD = re.compile(r"^([HG])(\d{1,5})$")


def word(db, name):
    found = WORD.match(name)
    body = found and page.get(db, found[1], int(found[2]))
    if not body:
        raise NotHere(f"No word has the number {name}.")
    return body


def reading(kind):
    """A record of the reading pages, by its kind."""
    make, problem = RECORDS_TO_READ[kind]

    def bring(db, name):
        body = make(db, name)
        if not body:
            raise NotHere(problem.format(name))
        return body
    return bring


def one_claim(db, name):
    body = packet.for_claim(db, int(name)) if name.isdecimal() and len(name) < 6 else None
    if not body:
        raise NotHere(f"No claim has the number {name}.")
    return body


def one_lesson(db, name):
    body = lessons.get(db, int(name)) if name.isdecimal() and len(name) < 4 else None
    if not body:
        raise NotHere(f"No lesson has the number {name}.")
    return body


def letter_drill(db, pair):
    if pair not in letters.PAIRS:
        raise NotHere("There is no exercise for these letters.")
    return letters.drill(db, pair)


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


def two(shape, make, problem):
    """A record about two places, named with a line between them."""
    def bring(db, name):
        found = re.fullmatch(f"({shape})-({shape})", name)
        body = found and all(refs.verses(db, refs.parse(ref)) for ref in found.groups()) and make(db, *found.groups())
        if not body:
            raise NotHere(problem)
        return body
    return bring


def sheet(db, name):
    """A piece of a map, as bytes."""
    found = re.fullmatch(r"(\w+)/(\d)/(\d{1,3})\.(\d{1,3})", name)
    if not found or found[1] not in tiles.LANGUAGES or int(found[2]) >= len(tiles.index(home() / "links", found[1])):
        raise NotHere("There is no such piece of the map.")
    return tiles.sheet(home() / "links", found[1], *map(int, found.groups()[1:]))


def pairs(db, name):
    body = pair.chapter(db, name, margin.luck) if re.fullmatch(r"\w{2,7}\.\d{1,3}", name) else None
    if not body:
        raise NotHere(f"No chapter is called {name}.")
    return body


def streams(db, name):
    """A word, or several with a plus between them, followed from Hebrew into Greek and English."""
    codes = name.split("+")
    body = river.river(db, codes) if len(codes) < 7 and all(map(WORD.match, codes)) and {c[0] for c in codes} in ({"H"}, {"G"}) else None
    if not body:
        raise NotHere(f"There is nothing to follow for {name}.")
    return body


VERSE, CHAPTER = r"\w{2,7}\.\d{1,3}\.\d{1,3}", r"\w{2,7}\.\d{1,3}"
RECORDS = {"river": streams, "map": sheet, "pairs": pairs, "bridge": two(VERSE, pair.page, "One of these two verses does not exist."), "visions": two(CHAPTER, visions.page, "One of these two chapters does not exist."),
           "word": word, "claim": one_claim, "lesson": one_lesson, "letters": letter_drill} | {kind: reading(kind) for kind in RECORDS_TO_READ}
LISTS = {"maps": lambda db: pair.maps(db, home() / "links"), "chapters": visions.pages, "strongest": pair.strongest, "exhibits": exhibit.listing, "books": chapter.books, "claims": store.listing, "lessons": lessons.listing}


def record(db, path):
    """The record behind a /data/ address. The public site keeps the same records as files under the same names."""
    name = path.removesuffix(".json")
    if name in LISTS:
        return LISTS[name](db)
    kind, _, rest = name.partition("/")
    if kind not in RECORDS:
        raise NotHere("There is nothing at this address.")
    return RECORDS[kind](db, rest)


def file(path):
    """A file of the site, and nothing outside its folder."""
    if path.lstrip("/") == "how.html":
        return KINDS[".html"], shell.dress(how.page().decode()).encode()
    at = (WEB / path.lstrip("/").replace("\0", "")).resolve()  # a letter that ends a name early is in no name of ours
    if "\0" in path or not at.is_relative_to(WEB) or not at.is_file() or at.suffix not in KINDS:
        raise NotHere("There is nothing at this address.")
    return KINDS[at.suffix], shell.dress(at.read_text(encoding="utf-8")).encode() if at.suffix == ".html" else at.read_bytes()


def first(db, asked):
    """The one HTML page, with the readable form of the address already inside it."""
    text = (WEB / "index.html").read_text(encoding="utf-8")
    name, body = readable.page(db, asked, RECORDS | LISTS | {"find": find, "ask": ask})
    if body:
        text = re.sub(r"(?s)<!-- home -->.*<!-- end home -->", lambda _: body, text)
        text = text.replace("<title>", f"<title>{html.escape(name)} · ", 1)
    return shell.dress(text).encode()


def own(db, mine, path, asked, sent, date):
    """(status, kind, body) for the person's own part. sent is None for reading, a dictionary for a change, and bytes for a file."""
    table = person.READ | desk.READ if sent is None else desk.GIVEN if isinstance(sent, bytes) else person.CHANGE | desk.CHANGE
    does = table.get(path.removeprefix("/mine/"))
    try:
        if not does:
            raise NotHere("There is nothing at this address.")
        found = does(db, mine, asked if sent is None else sent, date)
        if isinstance(found, bytes):
            return 200, "application/octet-stream", found
        if callable(found):  # an answer that comes in steps, one line of JSON for each
            return 200, "application/x-ndjson; charset=utf-8", lambda write: found(lambda step: write(as_json(step) + b"\n"))
        return 200, KINDS[".json"], as_json(found)
    except NotHere as err:
        return 404, KINDS[".json"], as_json({"problem": str(err)})
    except ValueError as err:
        return 400, KINDS[".json"], as_json({"problem": str(err)})
    except Busy as err:
        return 503, KINDS[".json"], as_json({"problem": str(err)})


def answer(db, path, asked):
    """(status, kind, body) for one request."""
    try:
        if path == "/":
            return 200, KINDS[".html"], first(db, asked)
        if path == "/find":
            return 200, KINDS[".json"], as_json(find(db, asked.get("q", "")))
        if path == "/ask":
            return 200, KINDS[".json"], as_json(ask(db, asked.get("q", "")))
        if path.startswith("/data/"):
            body = record(db, path[6:])
            return (200, "application/octet-stream", body) if isinstance(body, bytes) else (200, KINDS[".json"], as_json(body))
        if path == "/share":  # a phone hands over what was shared, and the answer page opens with the words alone
            return 303, KINDS[".txt"], share.address(share.words(*(asked.get(k, "") for k in ("title", "text", "url")))).encode()
        if path == "/sw.js":
            return 200, KINDS[".js"], shell.worker()
        kind, body = file(path)
        return 200, kind, body
    except NotHere as err:
        if path == "/":
            return 404, KINDS[".html"], (WEB / "index.html").read_bytes()
        return 404, KINDS[".json"], as_json({"problem": str(err)})


def as_json(body):
    return json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
