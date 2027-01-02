"""The form a model fills: four sentences at most, and with each the ids of the facts it stands on. Whatever stands outside the form is thrown away."""

import json

MOST, LONGEST = 4, 300

RULES = """You shorten facts about the Bible for a neighbor. Use only the facts below. Write one to four short, plain sentences that answer the question.
- Do not add a verse, a number, a date, a name, a root or a reading that is not in the facts.
- When you retell a verse, keep the order of its words.
- Numbers stay beside the word they belong to, such as: tsela has 41 uses, 19 of them in Exodus.
- To say that something is missing, write: The verse does not say apple.
- No preaching, no praise, no insult, no guess about why.
Answer with this and nothing else: {"sentences": [{"text": "...", "ids": ["verse:...", "word:..."]}]}
Every sentence needs at least one id from the facts."""


def facts(packet):
    """{id: line}: each fact of a packet as the model is shown it, and as the Witness will hold it against the answer."""
    out = {}
    for v in packet["verses"]:
        glosses = " / ".join(gloss for *_, gloss in v["words"] if gloss)
        out[v["id"]] = f"{v['title']}. King James: {v['versions'].get('kjv', '')} Web: {v['versions'].get('web', '')} Word by word: {glosses}"
    for w in packet["words"]:
        line = f"{w['word']} {w['sound']} means {w['gloss']}. {w['count']} uses"
        line += ", " + ", ".join(f"{n} in {book}" for book, n in w["books"]) if w["books"] else ""
        if w["partners"]:
            line += ". " + ("The old Greek has " if w["language"] == "H" else "It stands for the Hebrew ") + ", ".join(f"{sound} {percent}%" for _, sound, percent in w["partners"])
        out[w["id"]] = line + "."
    for link in packet["links"]:
        out[link["id"]] = f"{link['titles'][0]} and {link['titles'][1]} share rare words. {link['odds']}"
    return out


def text(packet):
    """Exactly what would be sent: the rules, the question, and the packet's own facts. Nothing else is at hand here, so nothing else can slip in."""
    return f"{RULES}\n\nQUESTION: {packet['asked']}\n\nFACTS:\n" + "\n".join(f"[{name}] {line}" for name, line in facts(packet).items())


def read(said, packet):
    """[{text, ids}]: the sentences with at least one real id. Everything else the model wrote is dropped."""
    start, known = said.find("{"), facts(packet)
    while start >= 0:
        try:
            found, _ = json.JSONDecoder().raw_decode(said[start:])
            break
        except ValueError:
            start = said.find("{", start + 1)
    else:
        return []
    rows = found.get("sentences") if isinstance(found, dict) else None
    out = []
    for row in rows if isinstance(rows, list) else ():
        line, ids = (row.get("text"), row.get("ids")) if isinstance(row, dict) else (None, None)
        if isinstance(line, str) and isinstance(ids, list) and 0 < len(line.strip()) <= LONGEST and ids and all(isinstance(i, str) and i in known for i in ids):
            out.append({"text": " ".join(line.split()), "ids": list(dict.fromkeys(ids))})
    return out[:MOST]
