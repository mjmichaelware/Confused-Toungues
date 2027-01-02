"""New answers wait here for a person. Nothing in the drawer is shown as checked, and it never mixes with the book's own claims."""

import json

from src.claim import tone
from src.claim.history import now
from src.data.store import writing


def put(mine, packet, **written):
    """Keep a packet as a proposed entry, with any written lines beside it. The same claim again replaces nothing and returns the entry that is there."""
    wrong = [hit for field in ("says", "does_not", "argued", "aloud") for hit in tone.voice(written.get(field, ""))]
    if wrong:
        raise ValueError("The book states facts and does not sneer. Change: " + "; ".join(wrong))
    body = packet | {k: v for k, v in written.items() if k in ("says", "does_not", "argued", "aloud")} | {"state": "proposed"}
    with writing(mine):
        row = mine.execute("SELECT number FROM entry WHERE claim = ?", (packet["claim"],)).fetchone()
        if row:
            return row["number"]
        return mine.execute("INSERT INTO entry (time, claim, state, body) VALUES (?, ?, 'proposed', ?)", (now(), packet["claim"], json.dumps(body, ensure_ascii=False))).lastrowid


def get(mine, number):
    """The entry as it stands. Its state comes from the drawer and not from the saved text, so it cannot call itself checked."""
    row = mine.execute("SELECT * FROM entry WHERE number = ?", (number,)).fetchone()
    return json.loads(row["body"]) | {"entry": number, "state": row["state"], "time": row["time"]} if row else None


def every(mine):
    return [{"entry": r["number"], "claim": r["claim"], "state": r["state"], "time": r["time"]} for r in mine.execute("SELECT * FROM entry ORDER BY number")]


def keep(mine, number):
    """The person's yes. Only a person calls this; it is a button and never a step in a plan."""
    with writing(mine):
        mine.execute("UPDATE entry SET state = 'kept' WHERE number = ?", (number,))


def throw_away(mine, number):
    with writing(mine):
        mine.execute("DELETE FROM change WHERE entry = ?", (number,))
        mine.execute("DELETE FROM entry WHERE number = ?", (number,))
