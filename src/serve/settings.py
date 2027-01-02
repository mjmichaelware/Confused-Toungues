"""One page of choices: help, sound, the day of rest, what the agent may use, and the model. A key goes in and never comes out again."""

import json
import os

from src.agent import limits, permit
from src.agent.model import port
from src.data.store import choose, setting
from src.learn import help, plan
from src.read import keeper, the_name
from src.serve.device import notice, schedule, speech

KEYS = "keys.json"


def _keys(folder):
    try:
        return json.loads((folder / KEYS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def key(folder, maker):
    """For the model's own file only. No page and no log is given this."""
    return _keys(folder).get(maker, "")


def put_key(folder, maker, value):
    """Keep a key, or forget it when the value is empty. The file is the person's alone, and no copy of their part holds it."""
    if maker not in port.MAKERS:
        raise ValueError("There is no such maker.")
    if any(c.isspace() for c in value) or len(value) > 400:
        raise ValueError("A key has no spaces in it.")
    held = _keys(folder) | {maker: value}
    folder.mkdir(parents=True, exist_ok=True)
    part = folder / (KEYS + ".part")
    with open(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as file:
        json.dump({name: kept for name, kept in held.items() if kept}, file)
    part.replace(folder / KEYS)


def page(mine, folder):
    """Every choice as it stands. Of a key it says only that there is one."""
    held, which = _keys(folder), setting(mine, "model", port.NONE)
    makers = [{"maker": name, "title": m.title, "says": m.says, "free": m.free, "needs_key": m.needs_key, "key": bool(held.get(name)), "name": setting(mine, f"model name {name}"),
               "address": setting(mine, f"model address {name}", m.address), "agreed": setting(mine, f"yes send {name}") == "yes"} for name, m in port.MAKERS.items()]
    return {"help": help.get(mine), "name": the_name.get(mine), "page": keeper.get(mine), "rest": plan.rest_day(mine), "limits": limits.get(mine), "listening": speech.allowed(mine), "listening_says": speech.SAYS,
            "notice": setting(mine, notice.NAME) == "on", "daily": schedule.listed(), "model": which, "makers": makers}


def change(mine, folder, sent):
    """One choice at a time. Returns the page as it then stands."""
    name, value = str(sent.get("name", "")), sent.get("value")
    if name == "limits":
        choose(mine, "limits", json.dumps(limits.read(value if isinstance(value, dict) else {})))
    elif name == "notice":
        choose(mine, notice.NAME, "on" if value is True else "off")
    elif name == "daily":
        schedule.put(folder) if value is True else schedule.take_off()
    elif name == "model":
        if value not in port.MAKERS and value != port.NONE:
            raise ValueError("There is no such maker.")
        choose(mine, "model", value)
    elif name in ("key", "model name", "model address", "yes send"):
        maker = str(sent.get("maker", ""))
        if maker not in port.MAKERS:
            raise ValueError("There is no such maker.")
        text = str(value or "").strip()
        if name == "key":
            put_key(folder, maker, text)
        elif name == "yes send":
            permit.agree(mine, "send", maker, value is True)
        else:
            if name == "model address":
                port.proper(maker, text)
                permit.agree(mine, "send", maker, False)  # another address is another reader; it is shown what leaves again
            choose(mine, f"{name} {maker}", text[:200])
    else:
        raise ValueError("There is no such choice.")
    return page(mine, folder)
