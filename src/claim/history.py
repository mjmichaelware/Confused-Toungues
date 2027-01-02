"""Corrections that keep what was there before. A line wiped clean hides the mistake."""

import datetime
import json

from src.data.store import writing

FIELDS = ("claim", "says", "does_not", "argued", "aloud")


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def change(mine, number, field, text, why):
    """Put new text in one field of an entry and keep the old text, the date and the reason."""
    if field not in FIELDS:
        raise ValueError(f"{field} is not a field that can be changed")
    if not why.strip():
        raise ValueError("Say why it changes. The reason is kept beside the old text.")
    with writing(mine):
        row = mine.execute("SELECT body FROM entry WHERE number = ?", (number,)).fetchone()
        if not row:
            raise ValueError(f"There is no entry {number}")
        body = json.loads(row["body"])
        before = body.get(field, "")
        if before == text:
            return body
        body[field] = text
        mine.execute("INSERT INTO change (entry, time, field, before, why) VALUES (?, ?, ?, ?, ?)", (number, now(), field, before, why.strip()))
        mine.execute("UPDATE entry SET body = ?, claim = ? WHERE number = ?", (json.dumps(body, ensure_ascii=False), body["claim"], number))
    return body


def versions(mine, number):
    """[{time, why, and the text of each field as it was then}], oldest first. The last one is what stands now."""
    row = mine.execute("SELECT body, time FROM entry WHERE number = ?", (number,)).fetchone()
    changes = mine.execute("SELECT * FROM change WHERE entry = ? ORDER BY number DESC", (number,)).fetchall()
    text = {f: json.loads(row["body"]).get(f, "") for f in FIELDS}
    out = []
    for c in changes:
        out.append({"time": c["time"], "why": c["why"], **text})
        text = text | {c["field"]: c["before"]}
    return [{"time": row["time"], "why": "first written", **text}] + out[::-1]
