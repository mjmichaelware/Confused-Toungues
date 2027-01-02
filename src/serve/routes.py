"""One address for each question. The names never change, so a link sent today still opens next year.

Pages: /?word=H6763  /?verse=Exod.26.20  /?find=hesed       Records: /data/word/H6763.json  /data/chapter/Exod.26.json  /data/books.json  /find?q=hesed
"""

import functools
import html
import json
import re
from pathlib import Path

from src.data.books import title
from src.lex import chapter, page, refs, search

WEB = Path(__file__).resolve().parents[2] / "web"
KINDS = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
         ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8", ".svg": "image/svg+xml", ".webmanifest": "application/manifest+json"}
WORD, CHAPTER = re.compile(r"^([HG])(\d{1,5})$"), re.compile(r"^(\w{2,7})\.(\d{1,3})$")


class NotHere(Exception):
    """Nothing at this address. The message is shown to the person."""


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


def find(db, text):
    """What a person typed, read three ways: a place, a word, a half-remembered verse."""
    text = text[:300]
    place = refs.parse(text)
    verses = refs.verses(db, place)
    return {"asked": text, "place": {"shown": refs.shown(place), "verses": verses[:200]} if verses else None,
            "words": search.words(db, text) if len(text.split()) < 4 else [], "verses": [] if verses else search.verses(db, text)}


RECORDS = {"word": word, "chapter": one_chapter}


def record(db, path):
    """The record behind a /data/ address. The public site keeps the same records as files under the same names."""
    name = path.removesuffix(".json")
    if name == "books":
        return chapter.books(db)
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


def _lines(rows):
    return "".join(f"<p>{line}</p>" for line in rows)


def readable(db, asked):
    """(title, HTML) for an address, without any script. The browser shows this first and the scripts then draw over it."""
    safe = functools.partial(html.escape, quote=True)
    if "word" in asked:
        body = word(db, asked["word"])
        if body["language"] == "G":
            lines = [f"GREEK: {body['count']:,} uses", "STANDS FOR: " + ", ".join(f"{h['word']} {h['sound']} ({h['gloss']}) {h['percent']}%" for h in body["hebrew"])]
        else:
            lines = page.as_printed(body) if body["rank"] else [f"{body['count']:,} uses"]
        places = ", ".join(f'<a href="?verse={b}.{r}">{safe(title(f"{b}.{r}"))}</a>' for b, found in body["uses"].items() for r in found[:200])
        note = [f"{safe(title(body['note']['verse']))}: {safe(body['note']['note'])}"] if body["note"] else []
        return f"{body['sound']}: {body['gloss']}", f"<h1><bdi lang=\"{'he' if body['language'] == 'H' else 'grc'}\">{safe(body['word'])}</bdi> {safe(body['sound'])}: {safe(body['gloss'])}</h1>" \
            + _lines(note + [safe(x) for x in lines]) + f"<p>{places}</p>"
    if "verse" in asked:
        where = asked["verse"].split(".")
        body = one_chapter(db, ".".join(where[:2]))
        rows = list(chapter.plain(body, asked["verse"] if len(where) > 2 else None))
        if not rows:
            raise NotHere(f"No verse is called {asked['verse']}.")
        language = "grc" if body["verses"][0]["plane"] == "greek" else "he"
        near = " ".join(f'<a href="?verse={at}">{safe(at)}</a>' for at in (body["before"], f"{body['book']}.{body['chapter']}", body["after"]) if at)
        return rows[0][0], f"<h1>{safe(rows[0][0])}</h1><p>{near}</p>" + "".join(
            f'<h2>{safe(a)}</h2><p lang="{language}" dir="{"ltr" if language == "grc" else "rtl"}">{safe(b)}</p><p><i>{safe(c)}</i></p><p>{safe(d)}</p>' for a, b, c, d in rows)
    if "find" in asked:
        got = find(db, asked["find"])
        rows = [f'<a href="?verse={v}">{safe(title(v))}</a>' for v in (got["place"] or {"verses": []})["verses"][:12]]
        rows += [f'<a href="?word={w["language"]}{w["number"]}">{safe(w["word"])} {safe(w["sound"])}</a> {safe(w["gloss"])}' for w in got["words"]]
        rows += [f'<a href="?verse={v["id"]}">{safe(title(v["id"]))}</a> {safe(v["text"])}' for v in got["verses"]]
        return f"Found for {got['asked']}", f"<h1>Found for {safe(got['asked'])}</h1>" + (_lines(rows) or "<p>Nothing was found.</p>")
    return "", ""


def shell(db, asked):
    """The one HTML page, with the readable form of the address already inside it."""
    text = (WEB / "index.html").read_text(encoding="utf-8")
    name, body = readable(db, asked)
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
