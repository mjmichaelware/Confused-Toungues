"""Phones stop programs without asking. On start, every plan with no effect is looked at, and done again if its own check says it was not finished."""

import datetime
import json

from src.agent import log

LIVE = 60  # seconds in which another program may still be answering a question


def again(kernel, makers):
    """Go on with what was cut off. Returns [(plan, effect)]."""
    out, now = [], datetime.datetime.now(datetime.timezone.utc)
    for row in log.unfinished(kernel.mine):
        name, given = json.loads(row["task"] or '["", ""]')
        if name not in makers:
            if (now - datetime.datetime.fromisoformat(row["time"])).total_seconds() > LIVE:
                log.add(kernel.mine, "agent", row["plan"], effect="It was cut off before the end. What you asked is kept; ask it again.", of=row["number"])
            continue
        task = makers[name](kernel, given)
        if task.done():
            effect = "It was finished already, or its day has passed."
            log.add(kernel.mine, "agent", row["plan"], effect=effect, of=row["number"])
        else:
            effect = kernel.one(task, row["number"])
        out.append((row["plan"], effect))
    return out
