"""Each page as plain HTML, for a browser with scripts off. The scripts, where they run, draw over it."""

import html
import re

from src.claim import plain
from src.data.books import title
from src.lex import river
from src.lex.page import as_printed
from src.read import chapter
from src.serve.nothere import NotHere

RUN = re.compile("([\u0590-\u05ff](?:[\u0590-\u05ff\\s]*[\u0590-\u05ff])?)|([\u0370-\u03ff\u1f00-\u1fff](?:[\u0370-\u03ff\u1f00-\u1fff\\s\u2019]*[\u0370-\u03ff\u1f00-\u1fff])?)")


def safe(text):
    """Text that cannot become code, with each run of Hebrew or Greek set apart and named."""
    return RUN.sub(lambda m: f'<bdi lang="he" dir="rtl">{m[1]}</bdi>' if m[1] else f'<bdi lang="grc">{m[2]}</bdi>', html.escape(text, quote=True))


def _link(kind, key, text):
    return f'<a href="?{kind}={html.escape(str(key), quote=True)}">{safe(text)}</a>'


def _lines(rows):
    return "".join(f"<p>{line}</p>" for line in rows)


def _word(body):
    if body["language"] == "G":
        lines = [f"GREEK: {body['count']:,} uses", "STANDS FOR: " + ", ".join(f"{h['word']} {h['sound']} ({h['gloss']}) {h['percent']}%" for h in body["hebrew"])]
    else:
        lines = as_printed(body) if body["rank"] else [f"{body['count']:,} uses"]
    places = ", ".join(_link("verse", f"{b}.{r}", title(f"{b}.{r}")) for b, found in body["uses"].items() for r in found[:200])
    note = [f"{title(body['note']['verse'])}: {body['note']['note']}"] if body["note"] else []
    name = f"{body['sound']}: {body['gloss']}"
    return name, f"<h1>{safe(body['word'] + ' ' + name)}</h1>" + _lines(map(safe, note + lines)) + _lines(_link("claim", n, c) for n, c in body["claims"]) + f"<p>{places}</p>"


def _verses(body, asked):
    rows = list(chapter.plain(body, asked if asked.count(".") > 1 else None))
    if not rows:
        raise NotHere(f"No verse is called {asked}.")
    language, way = ("grc", "ltr") if body["verses"][0]["plane"] == "greek" else ("he", "rtl")
    near = " ".join(_link("verse", at, at) for at in (body["before"], f"{body['book']}.{body['chapter']}", body["after"]) if at)
    said = [c for v in body["verses"] if v["id"] == asked for c in v.get("claims", ())]
    return rows[0][0], f"<h1>{safe(rows[0][0])}</h1><p>{near}</p>" + "".join(
        f'<h2>{safe(a)}</h2><p lang="{language}" dir="{way}">{html.escape(b)}</p><p><i>{safe(c)}</i></p><p>{safe(d)}</p>' for a, b, c, d in rows) + _lines(_link("claim", n, c) for n, c in said)


def _before(body):
    """What to know before a chapter."""
    words = lambda rows: ", ".join(f"{w['word']} {w['sound']} ({w['gloss']})" for w in rows)  # noqa: E731
    at = f"{body['book']}.{body['chapter']}"
    rows = [f"{body['verses']} verses, {body['words']} words, {body['different']} of them different.", f"Number {body['place']} of {body['of']}, from the easiest chapter to the hardest.", f"Its own words: {words(body['own'])}.",
            f"Worth learning first: {words(body['learn'])}."]
    return f"Before you read {body['title']}", f"<h1>{safe(body['title'])}</h1>" + _lines(map(safe, rows)) + _lines([_link("verse", at, "Start reading")])


def _uses(body):
    """The first hundred uses, each with its line."""
    line = lambda r: safe("".join(text + after for text, after in r["words"]).strip())  # noqa: E731
    return f"Every use of {body['sound']}", f"<h1>{safe(body['form'] + ' ' + body['sound'])}</h1><p>{body['count']:,} uses</p>" + _lines(_link("verse", r["verse"], r["title"]) + " " + line(r) for r in body["rows"])


def _claim(body):
    rows = [(head, line) for head, line in plain.lines(body) if head not in ("CLAIM", "ALSO ASKED")]
    return body["claim"], f"<h1>{safe(body['claim'])}</h1>" + "".join(f"<p><b>{safe(head.capitalize())}.</b> {safe(line)}</p>" for head, line in rows) \
        + _lines(_link("verse", v["verse"], v["title"]) for v in body["verses"]) + _lines(_link("claim", n, c) for n, c in body["others"])


def _claims(sections):
    return "What people say", "<h1>What people say</h1>" + "".join(f"<h2>{safe(name)}</h2><ul>" + "".join(f"<li>{_link('claim', n, c)}</li>" for n, c in rows) + "</ul>" for name, rows in sections)


def _piece(body, p):
    if isinstance(p, str):
        return safe(p)
    return _link("verse", p[1], body["verses"][p[1]]["title"]) if p[0] == "verse" else safe(f"{p[1]} ({p[2]})")


def _cell(given):
    """Text, or [kind, key, text] for something that opens."""
    return safe(given) if isinstance(given, str) else _link(given[0], given[1], " ".join(given[2:]))


def _table(rows):
    return "<table>" + "".join("<tr>" + "".join(f"<td>{_cell(cell)}</td>" for cell in row) + "</tr>" for row in rows) + "</table>"


def _lesson(body):
    out = [f"<h1>Lesson {body['number']}. {safe(body['title'])}</h1>"]
    for head, pieces in body["lines"]:
        out.append(_table(pieces[0][1]) if pieces[0][0] == "table" else f"<h2>{safe(head.capitalize())}</h2><p>{''.join(_piece(body, p) for p in pieces)}</p>")
        out += [f"<p>{safe(' '.join(w[0] for w in v['words']))}</p>{_lines(safe(f'{w[0]} {w[2]}, {w[4]}') for w in v['words'])}" for p in pieces if p[0] == "verse" and head == "READ" for v in [body["verses"][p[1]]]]
    return body["title"], "".join(out) + _lines(_link("lesson", n, f"Lesson {n}") for n in (body["before"], body["after"]) if n)


def _lessons(sections):
    return "Lessons", "<h1>Lessons</h1>" + "".join(f"<h2>{safe(name)}</h2><ol>" + "".join(f'<li value="{n}">{_link("lesson", n, t)}</li>' for n, t in rows) + "</ol>" for name, rows in sections)


def _found(got):
    rows = [_link("verse", v, title(v)) for v in (got["place"] or {"verses": []})["verses"][:12]]
    rows += [_link("claim", c["number"], c["claim"]) for c in got["claims"]]
    rows += [_link("word", f"{w['language']}{w['number']}", f"{w['word']} {w['sound']}") + " " + safe(w["gloss"]) for w in got["words"]]
    rows += [_link("verse", v["id"], title(v["id"])) + " " + safe(v["text"]) for v in got["verses"]]
    return f"Found for {got['asked']}", f"<h1>Found for {safe(got['asked'])}</h1>" + (_lines(rows) or "<p>Nothing was found.</p>")


ASK = ('<h1>Ask</h1><p>Something you heard, a place, a word, or a page in Hebrew.</p><form action="./"><p><label for="ask">Your question</label></p><p><input id="ask" name="ask" autocomplete="off"></p>'
       '<p><button>Ask</button></p></form><p>Speaking and photos need scripts, which are off in this browser.</p>')
YOURS = {"log": ("What it did", "hebrew status"), "settings": ("Settings", "hebrew status"), "learn": ("Today", ""), "train": ("The trainer", ""), "notes": ("Your notes", "")}


def _yours(name, command):
    """Your own part is drawn by scripts alone, so that no page of the book ever has it inside."""
    other = f" In Termux, the words {command} show what is running." if command else ' The <a href="?lesson=all">lessons</a> can be read without them.'
    return name, f"<h1>{name}</h1><p>This page needs scripts, which are off in this browser.{other}</p>"


def _words(rows):
    return ", ".join(f"{w['form']} {w['sound']} ({w['gloss']})" for w in rows)


def _map(rows):
    """The strongest links, for a browser that cannot draw the map."""
    return "The map", "<h1>Every verse beside every other</h1><p>The map needs scripts, which are off in this browser. These are its strongest links.</p>" \
        + _lines(f"{_link('bridge', f'{a}-{b}', f'{title(a)} and {title(b)}')} {bits} bits" for a, b, bits in rows)


def _bridge(body, asked):
    ends = asked.split("-")
    steps = [f"<h2>{safe(title(s['a']))} and {safe(title(s['b']))}</h2><p>{safe(_words(s['words']))}. {s['bits']} bits.</p>" for s in body["steps"]]
    common = f"<p>Words both have, too few or too common to prove anything: {safe(_words(body['common']))}.</p>" if body["common"] else ""
    return " and ".join(body["titles"]), f"<h1>{safe(' and '.join(body['titles']))}</h1>" + ("".join(steps) or "<p>Nothing holds these two together.</p>") + common + f"<p>{safe(body['odds'])}</p>" + _lines(_link("verse", v, title(v)) for v in ends)


def _pairs(rows):
    return "Ezekiel and John", "<h1>Ezekiel beside John</h1>" + _lines(_link("visions", f"{a}-{b}", " and ".join(names)) for a, b, names, _ in rows)


def _visions(body):
    """The shared words with their verses, then the two chapters one after the other."""
    shared = [(f"{w['form']} {w['sound']}", *(", ".join(str(v["number"]) for v in side if code in v["held"]) for side in body["sides"])) for code, w in body["words"].items()]
    text = "".join(f"<h2>{safe(name)}</h2>" + "".join(f"<p>{v['number']} {safe(' '.join(w[0] for w in v['words']))}</p><p><i>{safe(v['kjv'])}</i></p>" for v in side) for name, side in zip(body["titles"], body["sides"]))
    return " and ".join(body["titles"]), f"<h1>{safe(' and '.join(body['titles']))}</h1>" + _table([("Word", *body["titles"]), *shared]) + text


def _river(body):
    parts = [f"<h2>{a} to {b}</h2>" + _table(rows) for (a, b), rows in zip([("Hebrew", "Greek"), ("Greek", "English")], river.rows(body))]
    return "A river of words", "<h1>From Hebrew through Greek into English</h1>" + "".join(parts)


def _exhibit(body):
    """The same facts as the pictures, each as its table."""
    say = lambda pieces: "".join(map(_cell, pieces))  # noqa: E731
    shown = "".join((f"<h2>{safe(b['head'])}</h2>" if b["head"] else "") + _table([b["table"][0], *b["table"][1]]) for b in body["show"])
    go = _lines(f'<a href="{html.escape(to, quote=True)}">{safe(text)}</a>' for text, to in body["go"])
    near = " ".join(_link("exhibit", *n) for n in body["near"] if n)
    return body["title"], f"<h1>{safe(body['title'])}</h1>" + _lines(map(say, body["say"])) + shown + f"<h2>What this does not say</h2><p>{say(body['not'])}</p>" + go + f"<p><i>{safe(body['source'])}</i></p><p>{near}</p>"


def _exhibits(rows):
    return "Exhibits", "<h1>Exhibits</h1>" + _lines(f"{_link('exhibit', name, text)}<br>{safe(line)}" for name, text, line in rows)


def page(db, asked, get):
    """(title, HTML) for an address, or two empty texts for the first page. get holds the functions that bring each kind of record."""
    kind = next((key for key in asked if (asked[key].strip() or key in ("ask", "bridge")) and key in ("word", "verse", "chapter", "uses", "claim", "ask", "find", "lesson", "map", "bridge", "visions", "river", "exhibit")), "")  # the first one named is the page; a word after a verse is only lit
    if kind == "word":
        return _word(get["word"](db, asked["word"]))
    if kind == "verse":
        return _verses(get["chapter"](db, ".".join(asked["verse"].split(".")[:2])), asked["verse"])
    if kind == "chapter":
        return _before(get["about"](db, ".".join(asked["chapter"].split(".")[:2])))
    if kind == "uses":
        return _uses(get["uses"](db, f"book.0.{asked['uses']}"))
    if kind == "claim":
        return _claims(get["claims"](db)) if asked["claim"] == "all" else _claim(get["claim"](db, asked["claim"]))
    if kind == "lesson":
        return _lessons(get["lessons"](db)) if asked["lesson"] == "all" else _lesson(get["lesson"](db, asked["lesson"]))
    if kind == "map" and "-" not in asked["map"]:
        return _map(get["strongest"](db))
    if kind in ("map", "bridge") and "-" in asked[kind]:
        return _bridge(get["bridge"](db, asked[kind]), asked[kind])
    if kind == "bridge":
        return "Two verses", "<h1>What holds two verses together</h1><p>Choosing two verses needs scripts, which are off in this browser.</p>"
    if kind == "visions":
        return _visions(get["visions"](db, asked["visions"])) if "-" in asked["visions"] else _pairs(get["chapters"](db))
    if kind == "river":
        return _river(get["river"](db, asked["river"].replace(" ", "+")))
    if kind == "exhibit":
        return _exhibits(get["exhibits"](db)) if asked["exhibit"] == "all" else _exhibit(get["exhibit"](db, asked["exhibit"]))
    if kind == "ask" and not asked["ask"].strip():
        return "Ask", ASK
    if kind == "ask":
        return _claim(get["ask"](db, asked["ask"]))
    if kind == "find":
        return _found(get["find"](db, asked["find"]))
    return _yours(*YOURS[mine]) if (mine := next((key for key in asked if key in YOURS), "")) else ("", "")
