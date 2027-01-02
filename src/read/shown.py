"""The pieces an exhibit is made of. Each is filled from the database when it is asked for, and each brings the same facts as a plain table: {..., table: [heads, rows]}."""

import difflib
import re
from types import SimpleNamespace

from src.claim import packet, store
from src.claim.beside import notes
from src.claim.fill import count
from src.data import accents
from src.data.books import title
from src.data.clean import letters, reading
from src.data.load_english import ENGLISH
from src.lex import loss, river
from src.lex.sound import say
from src.link import chance, mirror
from src.read import use_list, versions

LATIN = {"latin": "Latin Vulgate"}


def _asked(one):
    return one if isinstance(one, dict) else {"verse": one}


def verse(db, one, groups=()):
    """A verse, or some words of it, with the chosen words lit. groups: ["H5959 G3933", "H1121"], each a color of its own; at: places lit by hand, in the first color."""
    one = _asked(one)
    body = packet.verse(db, one["verse"])
    language, words = body["language"], body["words"]
    if one.get("as") == "greek":  # the old Greek partner of each Hebrew word that has one
        language, words = "G", [[w["text"], " ", w["sound"], w["number"], w["gloss"]] for w in versions.greek(db, one["verse"], "hebrew")]
    first, last = one.get("words", [1, len(words)])
    color = {code: k for k, group in enumerate(groups) for code in group.split()}
    lit = {i: 0 if i in one.get("at", ()) else color.get(f"{language}{w[3]}") for i, w in enumerate(words, 1)}
    return {"verse": one["verse"], "title": body["title"], "name": one.get("name", ""), "language": language, "words": words[first - 1:last], "lit": [[i - first, k] for i, k in lit.items() if k is not None and first <= i <= last],
            "cut": [first > 1, last < len(words)], "english": "" if one.get("as") else body["versions"].get("kjv", "")}


def _line(one, only=None):
    """The words of a verse as text for a table, or only some of them."""
    return "".join(w[0] + (w[1] if w[1].startswith("־") else " ") for i, w in enumerate(one["words"]) if only is None or i in only).strip()


def verses(db, block):
    """Verses laid one under another, beside each other, in a triangle, or one after the other at a touch. Words of one color are tied by threads."""
    held = [verse(db, one, block.get("lit", ())) for one in block["verses"]]
    return {"lay": block.get("lay", "down"), "threads": block.get("threads", False), "turn": block.get("turn", ""), "verses": held,
            "table": [["Verse", "The words lit", "King James"], [[f"{v['title']} {v['name']}".strip(), _line(v, {i for i, _ in v["lit"]}), v["english"]] for v in held]]}


def _falls(use, nth, pattern):
    """Whether a use lies at a place: a book, a chapter, a verse, or 'Lev.20.25#2' for the second use in a verse."""
    place, _, which = pattern.partition("#")
    return (use["verse"] + ".").startswith(place + ".") and (not which or int(which) == nth)


def groups(db, block):
    """Every use of a word, sorted by hand into named groups. What nobody sorted is counted and said."""
    uses, seen, held = use_list.every(db, block["word"]), {}, [[] for _ in block["groups"]]
    for use in uses:
        nth = seen[use["verse"]] = seen.get(use["verse"], 0) + 1
        at = next((k for k, (_, places) in enumerate(block["groups"]) if any(_falls(use, nth, p) for p in places)), None)
        if at is not None:
            held[at].append(use)
    lined = [use_list.lined(db, rows) for rows in held]
    return {"word": block["word"], "groups": [{"name": name, "rows": rows} for (name, _), rows in zip(block["groups"], lined)], "rest": len(uses) - sum(map(len, held)), "count": len(uses),
            "table": [["Group", "Verse", "Word for word"], [[name, ["verse", r["verse"], r["title"]], r["gloss"]] for (name, _), rows in zip(block["groups"], lined) for r in rows]]}


def stream(db, block):
    body = river.river(db, block["words"].split("+"))
    return {"body": body, "table": [["From", "To", "Uses"], [row for rows in river.rows(body) for row in rows]]}


def compared(db, block):
    """One verse in several translations, each with the words that stand for one Hebrew word in a color by their sense."""
    at = db.execute("SELECT english_id FROM verse WHERE id = ?", (block["verse"],)).fetchone()[0]
    texts, find = dict(db.execute("SELECT plane, text FROM version WHERE verse = ?", (at,)).fetchall()), re.compile(rf"(?i)\b({'|'.join(sorted(block['words'], key=len, reverse=True))})\b")
    rows = []
    for code, name in {**{c: n for c, (n, _) in ENGLISH.items()}, **LATIN}.items():
        if code in texts:
            bits = [[bit, block["words"].get(bit.lower())] for bit in find.split(texts[code]) if bit]
            rows.append({"name": name, "language": "la" if code == "latin" else "en", "bits": bits})
    return {"verse": verse(db, block["verse"], [block["lit"]]), "senses": block.get("senses", []), "rows": rows,
            "table": [["Translation", "What it says there"], [[r["name"], ", ".join(b for b, k in r["bits"] if k is not None)] for r in rows]]}


def share(db, block):
    """In how many verses the King James has each of a few English words where the Hebrew has one. A verse counts for the first that fits."""
    found, total = dict.fromkeys(block["columns"], 0), 0
    for (text,) in db.execute("SELECT t.text FROM verse v JOIN version t ON t.plane = 'kjv' AND t.verse = v.english_id WHERE v.id IN (SELECT verse FROM use WHERE language = ? AND lemma = ?)", (block["word"][0], int(block["word"][1:]))):
        total += 1
        name = next((n for n, stems in block["columns"].items() if re.search(rf"(?i)\b({'|'.join(stems)})", text)), None)
        if name:
            found[name] += 1
    rows = [*found.items(), ["another word", total - sum(found.values())]]
    return {"total": total, "rows": [[name, n] for name, n in rows], "table": [["In the King James", "Verses", "Share"], [[name, f"{n:,}", f"{100 * n / total:.0f}%"] for name, n in rows]]}


def _word(db, at, whole=False):
    """One word, whole as it is written or without the small words joined to its front: [verse, place]"""
    row = db.execute("SELECT text, gloss, lemma FROM word WHERE verse = ? AND position = ?" if whole else
                     "SELECT text, gloss, lemma FROM piece WHERE verse = ? AND position = ? AND kind IN ('noun', 'verb', 'adjective') ORDER BY part", at).fetchone()
    return {"verse": at[0], "title": title(at[0]), "text": reading(row["text"]), "sound": say(row["text"].replace("/", "")), "gloss": row["gloss"], "word": f"H{row['lemma']}"}


def pairs_of_letters(db, block):
    """Two words letter under letter, with the letters that changed marked."""
    out = []
    for a, b in block["pairs"]:
        one, other = _word(db, a), _word(db, b)
        x, y = letters(one["text"]), letters(other["text"])
        ops = difflib.SequenceMatcher(None, x, y, False).get_opcodes()
        for word, text, k in ((one, x, 1), (other, y, 3)):
            kept = {i for op in ops if op[0] == "equal" for i in range(op[k], op[k + 1])}
            word["letters"] = [[letter, i in kept] for i, letter in enumerate(text)]
        out.append([one, other])
    return {"pairs": out, "table": [["Word", "Sound", "Word for word", "Verse"], [[w["text"], w["sound"], w["gloss"], ["verse", w["verse"], w["title"]]] for pair in out for w in pair]]}


def hand(db, block):
    """One word whose letter can be moved with a finger: a stroke drawn longer, or a letter hung above the line."""
    word, other = _word(db, block["word"], True), block["other"]
    return {"do": block["do"], "word": word, "letters": list(letters(word["text"])), "at": block["at"], "other": other, "say": block["say"],
            "table": [["Written", "Read as"], [[letters(word["text"]), block["say"][0]], [other, block["say"][1]]]]}


def doers(db, block):
    """Verses with every verb and the one the source names as its doer."""
    out = []
    for ref in block["verses"]:
        who = use_list.doers(db, "p.verse = ?", ref)
        verbs = [r for r in db.execute("SELECT position, text, gloss FROM piece WHERE verse = ? AND kind = 'verb' AND position IS NOT NULL ORDER BY part", (ref,))]
        out.append(verse(db, {"verse": ref, "at": [v["position"] for v in verbs]}) | {"verbs": [[v["position"] - 1, say(v["text"].replace("/", "")), v["gloss"], ", ".join(dict.fromkeys(n for _, n in who.get((ref, v["position"]), ()) if n)) or use_list.SILENT] for v in verbs]})
    return {"verses": out, "table": [["Verse", "Verb", "Word for word", "Who does it"], [[["verse", v["verse"], v["title"]], *row[1:]] for v in out for row in v["verbs"]]]}


def compare(db, block):
    """Two verses laid over each other: where the words are the same, where they part, and which word is the one who acts."""
    a, b = verse(db, block["a"]), verse(db, block["b"])
    ops = difflib.SequenceMatcher(None, [w[3] or w[0] for w in a["words"]], [w[3] or w[0] for w in b["words"]], False).get_opcodes()
    rows = [[op == "equal", [*range(i1, i2)], [*range(j1, j2)]] for op, i1, i2, j1, j2 in ops]
    said = lambda v, at: " ".join(v["words"][i][4] for i in at)  # noqa: E731
    return {"a": a, "b": b, "rows": rows, "who": block.get("who", [[], []]), "same": sum(len(r[1]) for r in rows if r[0]),
            "table": [["", a["title"], b["title"]], [["same" if same else "different", said(a, x), said(b, y)] for same, x, y in rows]]}


def matched(db, block):
    """Two chapters, thing by thing. What agrees and what does not are both told."""
    rows = []
    for name, same, one, other in block["rows"]:
        sides = [{"verse": v, "title": title(v), "words": [w for i, w in enumerate(body["words"], 1) if i in at], "language": body["language"]} for v, at in (one, other) for body in [packet.verse(db, v)]]
        rows.append({"name": name, "same": same, "sides": sides})
    say = lambda s: f"{' '.join(w[0] for w in s['words'])} {' '.join(w[4] for w in s['words'])}"  # noqa: E731
    return {"heads": block["heads"], "rows": rows, "table": [["", *block["heads"], ""], [[r["name"], *map(say, r["sides"]), "the same" if r["same"] else "different"] for r in rows]]}


def years(db, block):
    """Moments of one life on a line. An age stands only where the text gives one."""
    points = [{"verse": ref, "title": title(ref), "age": age, "name": name} for ref, age, name in block["points"]]
    return {"points": points, "table": [["Age", "Verse", "What happens"], [[str(p["age"] or "not told"), ["verse", p["verse"], p["title"]], p["name"]] for p in points]]}


def fold(db, block):
    """A verse as the tree of twos its chant marks make."""
    rows = db.execute("SELECT text, after FROM word WHERE verse = ? ORDER BY position", (block["verse"],)).fetchall()
    tree = accents.tree(block["verse"], [SimpleNamespace(text=r["text"], after=r["after"]) for r in rows])
    body, out = verse(db, block["verse"]), []

    def walk(node, deep):
        if not isinstance(node, int):
            at = [[i - 1 for i in accents.leaves(side)] for side in node[:2]]
            out.append([str(deep), *(_line(body, set(side)) for side in at)])
            walk(node[0], deep + 1)
            walk(node[1], deep + 1)
    walk(tree, 1)
    return {"verse": body, "tree": tree, "table": [["Cut", "First part", "Second part"], sorted(out, key=lambda r: int(r[0]))]}


def returns(db, block):
    """Verses whose words come back, in step or turned around, with the places of each word."""
    out = {}
    for way in ("step", "turned"):
        out[way] = []
        for ref in block[way]:
            rows = db.execute("SELECT u.position, u.lemma FROM use u JOIN lemma l ON l.language = 'H' AND l.number = u.lemma WHERE u.verse = ? AND u.language = 'H' AND substr(u.tag, 1, 1) IN ('N', 'V', 'A') AND l.name = 0 ORDER BY u.position, u.part", (ref,)).fetchall()
            chain = mirror.chain([r["lemma"] for r in rows], way == "turned")
            out[way].append(verse(db, ref) | {"lit": [[rows[i]["position"] - 1, k] for k, (p, q, _) in enumerate(chain) for i in (p, q)]})
    names = {"step": "in step", "turned": "turned around"}
    return out | {"table": [["How", "Verse", "The words, in order"], [[names[way], ["verse", v["verse"], v["title"]], _line(v, {i for i, _ in v["lit"]})] for way in names for v in out[way]]]}


def bars(db, block):
    """Counted beside what luck makes of the same words."""
    held = chance.numbers()
    rows = [{"name": name, "real": held[key]["real"], "luck": held[key]["shuffled"]} for name, key in block["rows"]]
    return {"rows": rows, "table": [["", "In the text", "By luck"], [[r["name"], f"{r['real']:,}", f"{r['luck']:,}"] for r in rows]]}


def lost(db, block):
    """The words that are hardest to find again from their Greek and from their English."""
    rows = []
    for number, row in loss.worst(db)[:block["most"]]:
        form = db.execute("SELECT form, sound, gloss FROM lemma WHERE language = 'H' AND number = ?", (number,)).fetchone()
        rows.append({"word": f"H{number}", "form": form["form"], "sound": form["sound"], "gloss": form["gloss"], **row})
    return {"rows": rows, "table": [["Word", "Uses", "Lost in Greek, in bits", "Lost in English, in bits"], [[f"{r['form']} {r['sound']}, {r['gloss']}", str(r["uses"]), f"{r['greek']:.1f}", f"{r['english']:.1f}"] for r in rows]]}


def claims(db, block):
    """One thing people say for each day."""
    rows = [{"day": day, "number": number, **{k: store.get(db, number)[k] for k in ("claim", "aloud")}} for day, number in block["days"]]
    return {"rows": rows, "table": [["Day", "People say", "You could say"], [[r["day"], ["claim", r["number"], r["claim"]], r["aloud"]] for r in rows]]}


def told(db, block):
    """What others have made of a verse, and where the old copies differ, from the notes that stand beside it. Or rows the exhibit brings itself."""
    rows = block.get("rows") or [["How it is read", r["reading"]] for r in notes("readings.json", block["verse"]) if r["claim"] == block.get("claim", r["claim"])] + [["The copies", r["note"]] for r in notes("manuscripts.json", block["verse"])]
    return {"rows": rows, "table": [["", ""], rows]}


def drawn(db, block):
    """A picture made of numbers that stand in the exhibit itself."""
    return {"held": block["held"], "table": block["table"]}


def counted(db, block):
    """How often a word stands in one place, and a plain nought where it does not. A word that the sources file under two numbers is named by both."""
    rows = [[name, sum(count(db, [code], place) for code in codes.split())] for name, codes, place in block["rows"]]
    return {"rows": rows, "table": [["", "Uses"], [[name, f"{n:,}"] for name, n in rows]]}


KINDS = {"verses": verses, "groups": groups, "river": stream, "versions": compared, "share": share, "letters": pairs_of_letters, "hand": hand, "doers": doers, "compare": compare, "matched": matched,
         "years": years, "fold": fold, "returns": returns, "bars": bars, "lost": lost, "claims": claims, "told": told, "bowl": drawn, "cities": drawn, "counted": counted}


def fill(db, block):
    return {"kind": block["kind"], "head": block.get("head", ""), **KINDS[block["kind"]](db, block)}
