"""Two things to look for in a verse: the verb, and whatever was moved in front of it."""

from src.data.grammar import decode
from src.learn import phrase

FINITE = set("pqiwhjv")  # done, not done, story, let me, let him, do it
ALWAYS_FIRST = set("qw")  # the story form and its future twin
CARRIES = {"noun", "adjective", "pronoun"}
ASKS = {"asking"}


def _pieces(db, ref):
    """position -> the grammar of each piece, and the whole word"""
    return [(r["position"], r["text"], r["grammar"][:1], r["grammar"][1:].split("/")) for r in db.execute("SELECT position, text, grammar FROM word WHERE verse = ? ORDER BY position", (ref,))]


def _verb(tags):
    return next((t for t in tags if t[:1] == "V" and t[2:3] in FINITE), None)


def verbs(db, ref):
    """For each half of a verse: its words, its verbs, and what to say when it has none. Many verses have none, because Hebrew does not need is."""
    tags, out = {p: t for p, _, _, t in _pieces(db, ref)}, []
    halves = phrase.lines(db, ref)
    for which, half in zip(("first half", "second half") if len(halves) > 1 else ("verse",), halves):
        found = [p for p in half if _verb(tags[p])]
        doing = [p for p in half if any(t[:1] == "V" and t[2:3] == "r" and t[-1:] == "a" for t in tags[p])]
        line = "" if found else f"The {which} has no verb of this kind. A word for the one who does it carries it." if doing else f"The {which} has no verb of its own."
        out.append({"words": half, "verbs": found, "doers": [] if found else doing, "line": line})
    if out and not any(h["verbs"] or h["doers"] for h in out):
        out[0]["line"] = "There is no verb at all. Hebrew does not need is."
    return out


def front(db, ref):
    """What was moved in front of the first verb: {verb, front, line}. A story form always stands first, so nothing is in front of it."""
    half = set((phrase.lines(db, ref) or [[]])[0])
    before = []
    for position, _, language, tags in _pieces(db, ref):
        if position not in half:
            break
        tag = _verb(tags)
        if tag and tag[2:3] in ALWAYS_FIRST:
            return {"verb": position, "front": [], "line": "The story form stands first here, as it always does. Nothing was moved."} if not before else {"verb": position, "front": before, "line": ""}
        if tag:
            return {"verb": position, "front": before, "line": "" if before else "The verb is first. Nothing was moved."}
        parts = [decode(t, language) for t in tags]
        if any(p.get("type") in ASKS for p in parts):
            return {"verb": None, "front": [], "line": "A question word stands first, as it does in English."}
        if any(p["kind"] in CARRIES for p in parts):
            before.append(position)
    return {"verb": None, "front": [], "line": "The first half has no verb, so nothing could be moved in front of it."}


def choose(db, kind, refs, many=3):
    """Verses out of these that suit the exercise."""
    good = (lambda r: front(db, r)["front"]) if kind == "front" else (lambda r: any(h["verbs"] for h in verbs(db, r)))
    out = []
    for ref in refs:
        if good(ref):
            out.append(ref)
            if len(out) == many:
                break
    return out
